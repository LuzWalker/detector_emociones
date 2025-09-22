import cv2
import os
import numpy as np
import requests
import threading
import queue
import time

SERVER_URL = 'http://192.168.1.77:5000/emocion'

# Cargar el modelo
method = 'LBPH'
model = cv2.face.LBPHFaceRecognizer_create()
model.read(os.path.join('modelos', f'modelo{method}.xml'))

dataPath = 'data'
emotionsList = os.listdir(dataPath)

# Cola para comunicación entre hilos
emotion_queue = queue.Queue(maxsize=1)
stop_event = threading.Event()

# Precargar emojis para mejor rendimiento
def cargar_emojis():
    ruta_emociones = os.path.join('..', 'servidor', 'static', 'emociones')
    emojis = {
        'Felicidad': cv2.imread(os.path.join(ruta_emociones, 'feliz.png')),
        'Enojo': cv2.imread(os.path.join(ruta_emociones, 'enojado.jpg')),
        'Sorpresa': cv2.imread(os.path.join(ruta_emociones, 'sorpresa.png')),
        'Tristeza': cv2.imread(os.path.join(ruta_emociones, 'tristeza.png'))
    }
    # Redimensionar todos los emojis de una vez
    for emotion, emoji in emojis.items():
        if emoji is not None:
            emojis[emotion] = cv2.resize(emoji, (150, 150))
    return emojis

emojis = cargar_emojis()

# Función para enviar emociones al servidor en segundo plano
def send_emotions():
    while not stop_event.is_set():
        try:
            emocion = emotion_queue.get(timeout=0.5)
            try:
                requests.post(SERVER_URL, json={'emocion': emocion}, timeout=1)
            except Exception as e:
                print("Error al enviar al servidor:", e)
        except queue.Empty:
            continue

# Iniciar captura de video
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: No se pudo abrir la cámara")
    exit()

# Configurar resolución para mejor rendimiento
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

faceClassif = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Iniciar hilo para enviar emociones
sender_thread = threading.Thread(target=send_emotions)
sender_thread.daemon = True
sender_thread.start()

# Variables para control de FPS
prev_time = 0
fps = 0
current_emotion = None
last_emotion_time = 0
emoji_display_time = 2  # Mostrar emoji por 2 segundos

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error: No se pudo leer el frame")
            break
        
        # Calcular FPS
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time)
        prev_time = curr_time
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Mostrar FPS
        cv2.putText(frame, f"FPS: {int(fps)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Detección de rostros (operación rápida)
        faces = faceClassif.detectMultiScale(gray, 1.3, 5)
        
        for (x, y, w, h) in faces:
            # Dibujar rectángulo alrededor del rostro
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Procesar reconocimiento de emociones
            rostro = cv2.resize(gray[y:y+h, x:x+w], (150, 150), interpolation=cv2.INTER_CUBIC)
            result = model.predict(rostro)
            emocion = emotionsList[result[0]]
            current_emotion = emocion
            last_emotion_time = time.time()
            
            # Mostrar emoción detectada
            cv2.putText(frame, emocion, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Enviar emoción al servidor (sin bloquear)
            try:
                emotion_queue.put_nowait(emocion)
            except queue.Full:
                pass
        
        # Mostrar emoji correspondiente a la última emoción detectada
        if current_emotion and (time.time() - last_emotion_time) < emoji_display_time:
            emoji = emojis.get(current_emotion)
            if emoji is not None:
                h_frame, w_frame = frame.shape[:2]
                x_offset = w_frame - 160
                y_offset = 10
                if y_offset + emoji.shape[0] <= h_frame and x_offset + emoji.shape[1] <= w_frame:
                    frame[y_offset:y_offset + emoji.shape[0], x_offset:x_offset + emoji.shape[1]] = emoji
        
        cv2.imshow('Cliente 1 - Detector de Emociones', frame)
        
        if cv2.waitKey(1) == 27:  # Tecla ESC
            break

finally:
    stop_event.set()
    sender_thread.join()
    cap.release()
    cv2.destroyAllWindows()
