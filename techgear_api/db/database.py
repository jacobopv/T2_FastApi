"""Conexión a MongoDB Atlas.

Autor: Jacobo Paniagua
"""
import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from pymongo import MongoClient

# Carga techgear_api/.env
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MONGO_USER = os.getenv("MONGO_USER", "")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD", "")
MONGO_CLUSTER = os.getenv("MONGO_CLUSTER", "localhost")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "techgear")

if MONGO_USER and MONGO_PASSWORD and MONGO_CLUSTER != "localhost":
    MONGO_URI = (
        f"mongodb+srv://{quote_plus(MONGO_USER)}:{quote_plus(MONGO_PASSWORD)}"
        f"@{MONGO_CLUSTER}/?retryWrites=true&w=majority"
    )
else:
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

client = MongoClient(MONGO_URI)
db = client[MONGO_DB_NAME]

productos_collection = db["productos"]
pedidos_collection = db["pedidos"]
usuarios_collection = db["usuarios"]
