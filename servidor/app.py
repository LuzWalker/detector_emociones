from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from db import get_connection
from flask import send_file
import csv 
import io
import psycopg2

app = Flask(__name__)
CORS(app)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/tendencias')
def tendencias():
    return render_template('tendencias.html')

@app.route('/emocion', methods=['POST'])
def recibir_emocion():
    data = request.get_json()
    emocion = data.get('emocion')

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO detecciones (emocion) VALUES (%s)", (emocion,))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'status': 'ok'})

@app.route('/emociones')
def obtener_emociones():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT emocion, COUNT(*) FROM detecciones GROUP BY emocion")
    data = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify(data)

# Nueva ruta para obtener datos temporales
@app.route('/emociones_temporales')
def obtener_emociones_temporales():
    conn = get_connection()
    cur = conn.cursor()
    
    # Obtener datos de los últimos 30 minutos agrupados por intervalo de 1 minuto
    cur.execute("""
        SELECT 
            DATE_TRUNC('minute', fecha) as intervalo,
            emocion,
            COUNT(*) as cantidad
        FROM detecciones 
        WHERE fecha >= NOW() - INTERVAL '30 minutes'
        GROUP BY intervalo, emocion
        ORDER BY intervalo
    """)
    data = cur.fetchall()
    cur.close()
    conn.close()

    # Procesar datos para el formato requerido por el gráfico
    processed_data = {}
    for row in data:
        intervalo = row[0].strftime('%H:%M')
        emocion = row[1]
        cantidad = row[2]
        
        if intervalo not in processed_data:
            processed_data[intervalo] = {}
        processed_data[intervalo][emocion] = cantidad

    return jsonify(processed_data)

# Ruta para obtener estadísticas generales
@app.route('/estadisticas')
def obtener_estadisticas():
    conn = get_connection()
    cur = conn.cursor()
    
    # Emoción más detectada
    cur.execute("""
        SELECT emocion, COUNT(*) as cantidad 
        FROM detecciones 
        GROUP BY emocion 
        ORDER BY cantidad DESC 
        LIMIT 1
    """)
    emocion_mas_detectada = cur.fetchone()
    
    # Total de detecciones
    cur.execute("SELECT COUNT(*) FROM detecciones")
    total_detecciones = cur.fetchone()[0]
    
    # Distribución porcentual
    cur.execute("""
        SELECT emocion, 
               COUNT(*) as cantidad,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM detecciones), 2) as porcentaje
        FROM detecciones 
        GROUP BY emocion 
        ORDER BY cantidad DESC
    """)
    distribucion = cur.fetchall()
    
    cur.close()
    conn.close()
    
    return jsonify({
        'emocion_mas_detectada': emocion_mas_detectada,
        'total_detecciones': total_detecciones,
        'distribucion': distribucion
    })

@app.route('/descargar_csv')
def descargar_csv():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT emocion, fecha FROM detecciones ORDER BY fecha DESC")
    registros = cur.fetchall()
    cur.close()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Emocion', 'Fecha'])
    writer.writerows(registros)
    output.seek(0)

    return send_file(io.BytesIO(output.getvalue().encode('utf-8')),
                     mimetype='text/csv',
                     download_name='emociones.csv',
                     as_attachment=True)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)