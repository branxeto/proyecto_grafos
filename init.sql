CREATE DATABASE parque_atracciones;
\c parque_atracciones;

CREATE TABLE atracciones (
    id VARCHAR(50) PRIMARY KEY, 
    nombre VARCHAR(255) NOT NULL,
    longitud DOUBLE PRECISION,
    latitud DOUBLE PRECISION,
    entityType VARCHAR(50) NOT NULL
);

CREATE TABLE tiempos_espera (
    id SERIAL PRIMARY KEY, 
    atraccion_id VARCHAR(50) NOT NULL,
    tiempo_espera_minutos INT NOT NULL,
    dia DATE NOT NULL,
    CONSTRAINT fk_atraccion
        FOREIGN KEY (atraccion_id) 
        REFERENCES atracciones(id) 
        ON DELETE CASCADE,
    CONSTRAINT uq_atraccion_dia UNIQUE (atraccion_id, dia)
);