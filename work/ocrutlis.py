import os

import cv2
import numpy as np
import pymongo
from PIL import Image
from fuzzywuzzy import process
from scipy.ndimage import interpolation as inter
from wand.image import Image as Im

widthImg = 540
heightImg = 740


def autocorrect(tup):
    p = []
    client = pymongo.MongoClient(os.environ["MONGO_URI"])
    db = client.pfe
    products = db.products.find({}, {"_id": 1, "name": 1})
    a = db.products.count_documents({})
    for i in range(a):
        p.append(products[i]["name"])
        print(p[i])
    # nothing to match against until the catalogue has been filled
    if not p:
        return tup
    for i in range(len(tup)):
        highest = process.extractOne(tup[i]['pname'], p)
        print(tup[i]['pname'])
        print('highest match', highest)
        if highest[1] > 70:
            tup[i]['pname'] = highest[0]
    return tup


def Processing(img):
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ret2, img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return img


def Processing1(img):
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    img = cv2.GaussianBlur(img, (3, 3), 1)
    img = cv2.Canny(img, 100, 100)
    kernel = np.ones((3, 3))
    img = cv2.dilate(img, kernel, iterations=1)
    img = cv2.erode(img, kernel, iterations=1)
    return img


def Processing2(img):
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    img = cv2.GaussianBlur(img, (3, 3), 1)
    ret2, img = cv2.threshold(img, 0, 127, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return img


def Processing3(img):
    with Im(filename='temp.jpeg') as i:
        i.morphology(method='erode', kernel='diamond')
        i.save(filename='morph-dilate.jpeg')
    img = np.array(Image.open('morph-dilate.jpeg'))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ret2, img = cv2.threshold(img, 0, 127, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return img


def preProcessing(img):
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ret2, img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return img


def findmyContours(img, imgContour):
    biggest = np.array([])
    maxArea = 0
    contours, hierarchy = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > 9000000:
            cv2.drawContours(imgContour, cnt, -1, (255, 0, 0), 3)
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
            if area > maxArea and len(approx) == 4:
                biggest = approx
                maxArea = area
    cv2.drawContours(imgContour, biggest, -1, (255, 0, 0), 20)

    return biggest


def reorder(myPoints):
    myPoints = myPoints.reshape((4, 2))
    myPointsNew = np.zeros((4, 1, 2), np.int32)
    add = myPoints.sum(1)

    myPointsNew[0] = myPoints[np.argmin(add)]
    myPointsNew[3] = myPoints[np.argmax(add)]
    diff = np.diff(myPoints, axis=1)
    myPointsNew[1] = myPoints[np.argmin(diff)]
    myPointsNew[2] = myPoints[np.argmax(diff)]

    return myPointsNew


def getWarp(img, biggest):
    biggest = reorder(biggest)
    pts1 = np.float32(biggest)
    pts2 = np.float32([[0, 0], [widthImg, 0], [0, heightImg], [widthImg, heightImg]])
    matrix = cv2.getPerspectiveTransform(pts1, pts2)
    imgOutput = cv2.warpPerspective(img, matrix, (widthImg, heightImg))

    imgCropped = imgOutput[20:imgOutput.shape[0] - 20, 20:imgOutput.shape[1] - 20]
    imgCropped = cv2.resize(imgCropped, (widthImg, heightImg))

    return imgCropped


def correct_skew(image, delta=1, limit=5):
    def determine_score(arr, angle):
        data = inter.rotate(arr, angle, reshape=False, order=0)
        histogram = np.sum(data, axis=1, dtype=float)
        score = np.sum((histogram[1:] - histogram[:-1]) ** 2, dtype=float)
        return histogram, score

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]

    scores = []
    angles = np.arange(-limit, limit + delta, delta)
    for angle in angles:
        histogram, score = determine_score(thresh, angle)
        scores.append(score)

    best_angle = angles[scores.index(max(scores))]

    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, best_angle, 1.0)
    corrected = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)
    return best_angle, corrected
