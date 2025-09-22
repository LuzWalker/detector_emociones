CREATE DATABASE emociones;

\c emociones;

CREATE TABLE detecciones (
    id SERIAL PRIMARY KEY,
    emocion VARCHAR(50),
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
