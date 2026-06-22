FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN set -ex \
    && apt-get update \
    && apt-get upgrade -y

WORKDIR /code

COPY ./requirements.txt /code/requirements.txt

RUN pip install -r /code/requirements.txt --no-cache-dir

COPY ./uploader_service ./uploader_service

EXPOSE 3800

ENTRYPOINT ["python", "-u", "uploader_service/kb_init_v2.py"]