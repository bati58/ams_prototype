FROM python:3.13-slim-bookworm
WORKDIR /srv/ams
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY vendor/ vendor/
RUN python -m pip install --no-cache-dir --no-index --find-links vendor bcrypt==5.0.0 \
 && python -m pip install --no-cache-dir --no-deps waitress==3.0.2
COPY . .
USER 10001:10001
ENTRYPOINT ["python","-B","deployed.py"]
CMD ["serve"]
