# Lili en WhatsApp, lista para Cloud Run. La página de Streamlit no usa este archivo.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir "google-genai>=1.0" "gspread>=6.0" "quickjs==1.19.4"

COPY pricex/ pricex/
COPY canales/ canales/
COPY datos/catalogo_simulado.json datos/
COPY tienda/lili.js tienda/catalogo.json tienda/

RUN useradd --create-home lili
USER lili

# Cloud Run indica el puerto en la variable PORT (8080 si no hay otra)
CMD ["python", "-m", "canales.whatsapp"]
