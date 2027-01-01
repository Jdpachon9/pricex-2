"""Lili se mudó a jdpachon9.github.io/lili. Esta aplicación solo muestra la dirección nueva.

Streamlit Community Cloud abre las aplicaciones dentro de un marco que no puede cambiar la dirección del navegador, así que no hay
redirección automática: la persona abre la página nueva con el botón."""
import streamlit as st

LILI = "https://jdpachon9.github.io/lili/"

st.set_page_config(page_title="Lili se mudó", page_icon="marca/lili-icono.png", layout="centered")
st.markdown(f"""
<style>
header, footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {{display: none !important}}
.stApp {{background: #64093a}}
.mudanza {{min-height: 70vh; display: grid; place-content: center; justify-items: center; gap: 16px; text-align: center; color: #fff}}
.mudanza p {{margin: 0; font-size: 1.1rem; color: #fff}}
.mudanza .titulo {{font-weight: 500; font-size: 2.3rem; line-height: 1.2}}
.mudanza a {{display: inline-block; margin-top: 8px; padding: 13px 28px; border-radius: 99px; background: #fff; color: #5a0833 !important; font-weight: 600; text-decoration: none}}
</style>
<div class="mudanza"><p class="titulo" role="heading" aria-level="1">Lili se mudó</p><p>Ahora atiende en <b>jdpachon9.github.io/lili</b></p><a href="{LILI}" target="_blank" rel="noopener">Ir con Lili</a></div>
""", unsafe_allow_html=True)
