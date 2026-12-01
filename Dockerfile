# Lili en WhatsApp, lista para Cloud Run. La página de Streamlit no usa este archivo.
# Los pasos para publicarla están en despliegue/WHATSAPP.md.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir "google-genai>=1.0" "gspread>=6.0"

COPY pricex/ pricex/
COPY canales/ canales/
COPY datos/catalogo_simulado.json datos/

RUN useradd --create-home lili
USER lili

# Cloud Run indica el puerto en la variable PORT (8080 si no hay otra)
CMD ["python", "-m", "canales.whatsapp"]
