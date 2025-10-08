# 🦾 Simulador de Brazo Robótico con Control por Gestos

Este proyecto implementa un **brazo robótico virtual controlado en tiempo real con gestos de la mano**, utilizando **MediaPipe** para la detección y **OpenCV** + **Tkinter** para la visualización interactiva.

## 🚀 Funcionalidades
- Detección de mano en tiempo real con **MediaPipe Hands**.
- Control del brazo robótico:
  - ✋ Mano abierta → mover rápido.
  - 🤏 Pinza (dedos juntos) → cerrar la garra.
  - 👋 Moviendo la mano → dirigir el brazo.
- Manipulación de objetos:
  - 📦 Caja, ⚽ Esfera, 🥫 Cilindro.
  - Posibilidad de agarrar y soltar dentro de zonas específicas.
- Zonas de ensamblaje con progreso visual.
- Panel de estadísticas en tiempo real (ángulos, estado de pinza, progreso).

## 🛠️ Tecnologías utilizadas
- Python 3.11+
- OpenCV
- MediaPipe
- Tkinter
- Pillow
- NumPy

## 🖥️ How to Run
```bash
git clone https://github.com/tu-usuario/gesture_interactions.git
cd gesture_interactions
python -m venv venv
source venv/Scripts/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
python gesture_interactions.py
