# use an official python base image
FROM python:3.11-slim

# set working directory inside container
WORKDIR /app

# copy requirements first so Docker caches the pip install layer
COPY requirements.txt .

# install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# copy the rest of the project
COPY . .

# create the uploads folder so it exists inside container
RUN mkdir -p uploads

# expose port 8000
EXPOSE 8000

# start the FastAPI server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
