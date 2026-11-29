# Usar Python 3.12
FROM python:3.12-alpine

# Establecer directorio del contenedor como '/src'
WORKDIR /src

# Traer el archivo requirements.txt desde fuera del directorio actual
COPY ../requirements.txt .

# Instalar dependencias especificadas en requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Exponer puerto 8000 del contenedor
EXPOSE 8000

# Inicializar servidor fastAPI para visualizar swagger
# CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/src"]
