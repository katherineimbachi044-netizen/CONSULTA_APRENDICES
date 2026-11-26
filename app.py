from flask import Flask, jsonify
from pymongo import MongoClient
from dotenv import load_dotenv
import os
import re
import unicodedata

# carga de variables del archivo .env

load_dotenv()

# Creacion de la aplicacion flask

app = Flask(__name__)

# Coneccion con mongodb Atlas

cliente = MongoClient(os.getenv("MONGO_URI"))

# Nombre de mi base de datos

db = cliente["CURSOS_CTPI_2026_KATHERINE"]

# Nombre de mi coleccion

aprendices = db["APRENDICES_BENAVIDES"]


# Identificar los nombre de las columnas csv

def normalizar(texto):
    texto = str(texto).upper().strip()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.replace("_", " ")


def obtener_campos():
    documento = aprendices.find_one()

    if documento is None:
        raise Exception("La colección no tiene registros")

    columnas = {normalizar(campo): campo for campo in documento.keys()}

    equivalencias = {
        "ficha": ["FICHA", "CODIGO FICHA", "CODIGO DE FICHA"],
        "programa": [
            "PROGRAMA",
            "NOMBRE PROGRAMA",
            "NOMBRE DEL PROGRAMA"
        ],
        "nivel": [
            "NIVEL",
            "NIVEL FORMACION",
            "NIVEL DE FORMACION"
        ],
        "estado_aprendiz": [
            "ESTADO APRENDIZ",
            "ESTADO DEL APRENDIZ"
        ],
        "estado_ficha": [
            "ESTADO FICHA",
            "ESTADO DE FICHA"
        ],
        "identificacion": [
            "IDENTIFICACION",
            "NUMERO DOCUMENTO",
            "DOCUMENTO"
        ],
        "nombre": [
            "NOMBRE",
            "NOMBRES"
        ],
        "primer_apellido": [
            "PRIMER APELLIDO"
        ],
        "segundo_apellido": [
            "SEGUNDO APELLIDO"
        ]
    }

    campos = {}

    for nombre, opciones in equivalencias.items():
        for opcion in opciones:
            if opcion in columnas:
                campos[nombre] = columnas[opcion]
                break

    return campos


def buscar_estado(campo, estado):
    return {
        campo: re.compile("^" + re.escape(estado) + "$", re.IGNORECASE)
    }


def buscar_programa(campo, programa):
    return {
        campo: re.compile(re.escape(programa), re.IGNORECASE)
    }


def convertir_ficha(ficha):
    if ficha.isdigit():
        return {"$in": [ficha, int(ficha)]}
    return ficha


# Consultar la cantidad total de aprendices

@app.route("/api/aprendices/cantidad", methods=["GET"])
def cantidad_aprendices():
    cantidad = aprendices.count_documents({})
    return jsonify({"cantidad": cantidad})


# cantidad de aprendices por nivel de formacion

@app.route("/api/aprendices/nivel", methods=["GET"])
def aprendices_por_nivel():
    campos = obtener_campos()

    resultado = list(aprendices.aggregate([
        {
            "$group": {
                "_id": "$" + campos["nivel"],
                "cantidad": {"$sum": 1}
            }
        },
        {
            "$project": {
                "_id": 0,
                "nivel_formacion": "$_id",
                "cantidad": 1
            }
        },
        {"$sort": {"nivel_formacion": 1}}
    ]))

    return jsonify(resultado)


# Listar programas de nivel Tecnólogo sin repetir

@app.route("/api/programas/tecnologo", methods=["GET"])
def programas_tecnologo():
    campos = obtener_campos()

    resultado = aprendices.distinct(
        campos["programa"],
        buscar_estado(campos["nivel"], "TECNÓLOGO")
    )

    return jsonify(resultado)


#  Aprendices ADSO que estan certificados

@app.route("/api/aprendices/adso/certificados", methods=["GET"])
def aprendices_adso_certificados():
    campos = obtener_campos()

    filtro = {
        campos["programa"]: re.compile("ADSO", re.IGNORECASE),
        campos["estado_aprendiz"]: re.compile(
            "^CERTIFICADO$", re.IGNORECASE
        )
    }

    resultado = list(aprendices.find(
        filtro,
        {
            "_id": 0,
            campos["ficha"]: 1,
            campos["nombre"]: 1,
            campos["primer_apellido"]: 1,
            campos["segundo_apellido"]: 1
        }
    ))

    return jsonify(resultado)


#  Aprendices por ficha que esten en estado de certificar

@app.route("/api/aprendices/por-certificar/<ficha>/<int:cantidad>",
           methods=["GET"])
def aprendices_por_certificar(ficha, cantidad):
    campos = obtener_campos()

    filtro = {
        campos["ficha"]: convertir_ficha(ficha),
        **buscar_estado(campos["estado_aprendiz"], "POR CERTIFICAR")
    }

    resultado = list(aprendices.find(
        filtro,
        {
            "_id": 0,
            campos["ficha"]: 1,
            campos["programa"]: 1,
            campos["identificacion"]: 1,
            campos["nombre"]: 1,
            campos["primer_apellido"]: 1,
            campos["segundo_apellido"]: 1
        }
    ).sort(campos["primer_apellido"], -1).limit(cantidad))

    return jsonify(resultado)


# Aprendices con estado de ficha Terminada por unificación

@app.route("/api/aprendices/ficha-unificada", methods=["GET"])
def ficha_unificada():
    campos = obtener_campos()

    filtro = buscar_estado(
        campos["estado_ficha"],
        "TERMINADA POR UNIFICACION"
    )

    resultado = list(aprendices.find(
        filtro,
        {
            "_id": 0,
            campos["ficha"]: 1,
            campos["identificacion"]: 1,
            campos["nombre"]: 1,
            campos["primer_apellido"]: 1,
            campos["segundo_apellido"]: 1
        }
    ))

    return jsonify(resultado)


# Aprendices del programa Visualización de Datos usando Power BI

@app.route("/api/aprendices/power-bi", methods=["GET"])
def aprendices_power_bi():
    campos = obtener_campos()

    filtro = buscar_programa(
        campos["programa"],
        "VISUALIZACION DE DATOS USANDO POWER BI"
    )

    resultado = list(aprendices.find(
        filtro,
        {
            "_id": 0,
            campos["programa"]: 1,
            campos["ficha"]: 1,
            campos["nombre"]: 1,
            campos["primer_apellido"]: 1,
            campos["segundo_apellido"]: 1
        }
    ))

    return jsonify(resultado)


# Cantidad de certificados de Power BI

@app.route("/api/aprendices/power-bi/certificados", methods=["GET"])
def cantidad_certificados_power_bi():
    campos = obtener_campos()

    filtro = {
        campos["programa"]: re.compile(
            "VISUALIZACION DE DATOS USANDO POWER BI",
            re.IGNORECASE
        ),
        campos["estado_aprendiz"]: re.compile(
            "^CERTIFICADO$", re.IGNORECASE
        )
    }

    cantidad = aprendices.count_documents(filtro)

    return jsonify({"cantidad": cantidad})


# Aprendices de la ficha 3312932 por estado

@app.route("/api/aprendices/ficha/3312932", methods=["GET"])
def aprendices_ficha_3312932():
    campos = obtener_campos()

    resultado = list(aprendices.aggregate([
        {
            "$match": {
                campos["ficha"]: convertir_ficha("3312932")
            }
        },
        {
            "$group": {
                "_id": "$" + campos["estado_aprendiz"],
                "aprendices": {
                    "$push": {
                        "ficha": "$" + campos["ficha"],
                        "identificacion": "$" + campos["identificacion"],
                        "nombre": "$" + campos["nombre"],
                        "primer_apellido": "$" + campos["primer_apellido"],
                        "segundo_apellido": "$" + campos["segundo_apellido"]
                    }
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "estado": "$_id",
                "aprendices": 1
            }
        }
    ]))

    return jsonify(resultado)


# Programas de nivel Complementaria Virtual sin repetir

@app.route("/api/programas/complementaria-virtual", methods=["GET"])
def programas_complementaria_virtual():
    campos = obtener_campos()

    resultado = aprendices.distinct(
        campos["programa"],
        buscar_estado(
            campos["nivel"],
            "COMPLEMENTARIA VIRTUAL"
        )
    )

    return jsonify(resultado)


#  para iniciar el servidor

if __name__ == "__main__":
    app.run(debug=True, port=5000)
    
    
print("Base de datos:", db.name)
print("Colección:", aprendices.name)
print("Cantidad:", aprendices.count_documents({}))    