import os

import flask
import pymongo
import ocr
from flask import request
import ocrutlis
from datetime import datetime
from dotenv import load_dotenv

# must run before any setting is read from the environment
load_dotenv()

app = flask.Flask(__name__)
app.config["DEBUG"] = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
dictionnary = {}
try:
    client = pymongo.MongoClient(os.environ["MONGO_URI"])
    db = client.API_Tickets
    T = db.ticketsData
except Exception as e:
    print(f"cannot connect to MongoDB: {e}")


@app.route('/do', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        p = request.form.get('url')
        if not p:
            return {"E0011": "missing ticket image url"}, 400
        user_nom = request.form.get('user_nom')
        user_prenom = request.form.get('user_prenom')
        user_email = request.form.get('user_email')
        user_date_naissance = request.form.get('user_date_naissance')
        user_genre = request.form.get('user_genre')
        userobj =  {"nom":user_nom,
                    "prenom":user_prenom,
                    "email":user_email,"date_naissance":user_date_naissance,"genre":user_genre}

        resultTraitement = ocr.traitement(p)
        if resultTraitement is None:
            return {"E0012": "store not recognised on this ticket"}, 422
        if hash(resultTraitement) in dictionnary.keys():
            return ({"Error122":"Ticket is already scanned"})
        else:
            dictionnary.update({hash(resultTraitement): resultTraitement.marketid})
        resultTraitement.tup = ocrutlis.autocorrect(resultTraitement.tup)
        result = dict(name=resultTraitement.name, total=resultTraitement.total, products=resultTraitement.tup, date=resultTraitement.date, time=resultTraitement.time)
        try:
            T.insert_one({"name": resultTraitement.name,
                          "total": resultTraitement.total,
                          "products": resultTraitement.tup,
                          "date": resultTraitement.date,
                          "time": resultTraitement.time,
                          "ticket_image_url": p,
                          "userobj": userobj,
                          "extractiondate": datetime.now().strftime("%m/%d/%Y, %H:%M:%S")})

            print("insert success")
        except Exception as e:
            print(f"could not insert object into MongoDB Atlas: {e}")
        return result

    return {"E0011": "verify ticket image (assure enough lightening and clear shot)"}


if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=app.config["DEBUG"])
