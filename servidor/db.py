import psycopg2

def get_connection():
    return psycopg2.connect(
        dbname='emociones',
        user='postgres',
        password='19944991',
        host='localhost',
        port='5432'
    )
