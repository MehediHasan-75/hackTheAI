# Use official Python image as base
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Set working directory inside the container
WORKDIR /app

# Install dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files into the container
COPY . /app/

# Expose port 8000
EXPOSE 8000

# Ensure the manage.py file path is correct and accessible
CMD ["sh", "-c", "python /app/manage.py migrate --noinput && python /app/manage.py runserver 0.0.0.0:8000"]
