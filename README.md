
App de Análisis Dimensional — Versión final personalizada para Nycoll
---------------------------------------------------------------
Archivos incluidos:
- app.py
- requirements.txt

Cómo usar (Windows):
1. Descomprime el ZIP en una carpeta (ej. Escritorio).
2. Abre PowerShell en la carpeta (Shift + clic derecho -> Abrir ventana de PowerShell aquí).
3. Ejecuta:
   py -3 -m pip install -r requirements.txt
   py -3 -m streamlit run app.py
4. Si Streamlit pide correo, presiona Enter para dejarlo en blanco.
5. Abre http://localhost:8501 si no se abre el navegador automáticamente.

Notas:
- Puedes añadir símbolos personalizados en el panel derecho indicando sus exponentes en L, M, T, I, Θ, N, J.
- La app permite ingresar cualquier fórmula personalizada para verificar su consistencia dimensional.
