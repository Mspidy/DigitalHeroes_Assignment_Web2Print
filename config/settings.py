import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR=Path(__file__).resolve().parent.parent; load_dotenv(BASE_DIR/'.env')
SECRET_KEY=os.getenv('SECRET_KEY','dev-only-change-this-secret-key'); DEBUG=os.getenv('DEBUG','True').lower()=='true'
ALLOWED_HOSTS=[x.strip() for x in os.getenv('ALLOWED_HOSTS','127.0.0.1,localhost,.vercel.app').split(',') if x.strip()]
INSTALLED_APPS=['django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','store',"cloudinary","cloudinary_storage",]
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF='config.urls'; TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.debug','django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION='config.wsgi.application'; ASGI_APPLICATION='config.asgi.application'

import os
import dj_database_url

DATABASE_URL = os.getenv("DATABASE_URL")

#if DATABASE_URL and DATABASE_URL.startswith(("postgresql://neondb_owner:npg_jYlxPB0Lasd9@ep-super-dawn-bb6g5qen-pooler.c-15.us-east-1.aws.neon.tech/neondb?channel_binding=require&sslmode=require")):
DATABASES = {
    "default": dj_database_url.parse(
        "postgresql://neondb_owner:npg_jYlxPB0Lasd9@ep-super-dawn-bb6g5qen-pooler.c-15.us-east-1.aws.neon.tech/neondb?channel_binding=require&sslmode=require",
        conn_max_age=600,
        conn_health_checks=True,
    )
}


#AUTH_PASSWORD_VALIDATORS=[{'NAME':'django.contrib.aSTORAGESuth.password_validation.UserAttributeSimilarityValidator'},{'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator'}]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE='en-us'; TIME_ZONE='Asia/Kolkata'; USE_I18N=True; USE_TZ=True
STATIC_URL='static/'; STATICFILES_DIRS=[BASE_DIR/'static']; STATIC_ROOT=BASE_DIR/'staticfiles'; MEDIA_URL='media/'; MEDIA_ROOT=BASE_DIR/'media'
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'; LOGIN_REDIRECT_URL='dashboard'; LOGOUT_REDIRECT_URL='home'
FILE_UPLOAD_MAX_MEMORY_SIZE=20*1024*1024; DATA_UPLOAD_MAX_MEMORY_SIZE=25*1024*1024

EMAIL_BACKEND=os.getenv('EMAIL_BACKEND','django.core.mail.backends.console.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST=os.getenv('EMAIL_HOST',''); EMAIL_PORT=int(os.getenv('EMAIL_PORT','587')); EMAIL_USE_TLS=os.getenv('EMAIL_USE_TLS','True').lower()=='true'; EMAIL_HOST_USER=os.getenv('EMAIL_HOST_USER',''); EMAIL_HOST_PASSWORD=os.getenv('EMAIL_HOST_PASSWORD',''); DEFAULT_FROM_EMAIL=os.getenv('DEFAULT_FROM_EMAIL','no-reply@digitalheroes.local')

CLOUDINARY_STORAGE = {
    "CLOUD_NAME": "xwrnbchg",
    "API_KEY": "293128338217443",
    "API_SECRET": "_nIQ2KXWyN4rhLTpGwKp44NBHbY",
    "SECURE": True,
}

STORAGES = {
    "default": {
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

MEDIA_URL = "/media/"