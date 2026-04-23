from decouple import config
from dotenv import load_dotenv
import os

GITFLIC_TOKEN = os.getenv('GITFLIC_TOKEN', 'default_token')

load_dotenv()
DEBUG = config("DEBUG", default=False, cast=bool)
SLEEP_TIME = config("SLEEP_TIME", default=1, cast=int)
#GITFLIC_TOKEN = config("GITFLIC_TOKEN", default=None, cast=str)
GITFLIC_FILE = config("GITFLIC_FILE",default="gitflic_version.json", cast=str)
