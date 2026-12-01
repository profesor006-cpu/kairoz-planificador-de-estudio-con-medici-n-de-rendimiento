# Dockerfile que define contenedor de apliación
# Autor: Yosgluis

# Usar Python 3.12
FROM python:3.12-alpine

# Establecer directorio del contenedor como '/src'
WORKDIR /app

# Traer el archivo requirements.txt desde fuera del directorio actual
COPY requirements.txt .

# Instalar dependencias especificadas en requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copiar directorio actual
COPY . .

# Exponer puerto 8501 del contenedor
EXPOSE 8501

# Arrancar aplicación
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
