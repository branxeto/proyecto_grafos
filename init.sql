CREATE DATABASE parque_atracciones;
\c parque_atracciones;

CREATE TABLE atracciones (
    id INT SERIAL PRIMARY KEY, 
    nombre VARCHAR(100) NOT NULL,
    longitud DECIMAL(10, 7) NOT NULL,
    latitud DECIMAL(10, 7) NOT NULL,
    entityType VARCHAR (30) NOT NULL
);

CREATE TABLE tiempos_espera (
    id INT SERIAL PRIMARY KEY, 
    atraccion_id INT NOT NULL,
    tiempo_actual TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    tiempo_espera_minutos INT NOT NULL,
    
    CONSTRAINT fk_atraccion
        FOREIGN KEY (atraccion_id) 
        REFERENCES atracciones(id) 
        ON DELETE CASCADE
);