#include <iostream>
#include <cmath>
#include <vector>
#include <unordered_map>
#include <utility>
#include <curl/curl.h>
#include <cstring>
#include <nlohmann/json.hpp>
#include <pqxx/pqxx>

using json = nlohmann::json;

struct Location {
    double longitude = 0.0;
    double latitude = 0.0;
    bool is_valid = false;
};

struct Atraction {
    std::string id;
    std::string name;
    std::string entityType;
    Location location;
};

void from_json(const json& j, Location& loc){
    if(!j.at("longitude").is_null() && !j.at("latitude").is_null()){
        j.at("longitude").get_to(loc.longitude);
        j.at("latitude").get_to(loc.latitude);
        loc.is_valid = true;
    } else {
        loc.is_valid = false;
    }
}

void from_json(const json& j, Atraction& e) {
    j.at("id").get_to(e.id);
    j.at("name").get_to(e.name);
    j.at("entityType").get_to(e.entityType);
    j.at("location").get_to(e.location);
}

typedef struct {
    char *string;
    size_t size;
} Response;

size_t write_chunk(void *data, size_t size, size_t nmemb, void *userdata);

// --- Funciones de distancia (Haversine) ---
const double RADIO_TIERRA = 6371000.0;

double a_radianes(double grados) {
    return grados * M_PI / 180.0;
}

double calcular_distancia_metros(double lat1, double lon1, double lat2, double lon2) {
    double dLat = a_radianes(lat2 - lat1);
    double dLon = a_radianes(lon2 - lon1);

    double a = std::sin(dLat / 2.0) * std::sin(dLat / 2.0) +
               std::cos(a_radianes(lat1)) * std::cos(a_radianes(lat2)) *
               std::sin(dLon / 2.0) * std::sin(dLon / 2.0);

    double c = 2.0 * std::atan2(std::sqrt(a), std::sqrt(1.0 - a));

    return RADIO_TIERRA * c;
}

int calcular_tiempo_caminata(double metros) {
    double minutos = metros / 80.0; // 80 metros por minuto
    return std::max(1, static_cast<int>(std::round(minutos)));
}
// ------------------------------------------

int main(void){
    CURL *curl = curl_easy_init();
    CURLcode result;

    if(curl == NULL){
        std::cerr << "HTTP request fail";
        return -1;
    }

    Response response;
    response.string = (char *) malloc(1);
    response.size = 0;

    curl_easy_setopt(curl, CURLOPT_URL, "https://api.themeparks.wiki/v1/entity/dae968d5-630d-4719-8b06-3d107e944401/children");
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_chunk);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, (void *) &response);

    result = curl_easy_perform(curl);

    if (result != CURLE_OK){
        std::cerr << "Error:" << curl_easy_strerror(result) << "\n";
        free(response.string);
        curl_easy_cleanup(curl);
        return -1;
    }

    try {
        json parse_json = json::parse(response.string);

        std::vector<Atraction> lista_atracciones;
        std::unordered_map<std::string, Atraction> mapa_por_nombre;

        for(const auto& item : parse_json["children"]) {
            if (item.contains("entityType") && item.at("entityType") == "ATTRACTION") {
                Atraction atr = item.get<Atraction>();
                lista_atracciones.push_back(atr);
                mapa_por_nombre[atr.name] = atr; 
            }
        }

        pqxx::connection conexion("dbname=parque_atracciones user=usuario password=usuario host=127.0.0.1 port=5432");
        if(conexion.is_open()){
            std::cout << "Conexion a base de datos exitosa" << std::endl;
        } else {
            std::cerr << "Error: No se pudo conectar.\n";
            free(response.string);
            curl_easy_cleanup(curl);
            return 1; 
        }
        pqxx::work transaccion(conexion);

        // Crear tablas
        transaccion.exec("CREATE TABLE IF NOT EXISTS atracciones ("
                         "id VARCHAR(50) PRIMARY KEY, "
                         "nombre VARCHAR(255), "
                         "latitud DOUBLE PRECISION, "
                         "longitud DOUBLE PRECISION, "
                         "entityType VARCHAR(50));");

        transaccion.exec("CREATE TABLE IF NOT EXISTS conexiones_parques ("
                         "id SERIAL PRIMARY KEY, "
                         "atraccion_1_id VARCHAR(50) NOT NULL, "
                         "atraccion_2_id VARCHAR(50) NOT NULL, "
                         "tiempo_recorrer INT NOT NULL, "
                         "CONSTRAINT fk_atraccion_1 FOREIGN KEY (atraccion_1_id) REFERENCES atracciones(id) ON DELETE CASCADE, "
                         "CONSTRAINT fk_atraccion_2 FOREIGN KEY (atraccion_2_id) REFERENCES atracciones(id) ON DELETE CASCADE);"
        );

        conexion.prepare("insertar_atraccion", 
            "INSERT INTO atracciones (id, nombre, latitud, longitud, entityType) "
            "VALUES ($1, $2, $3, $4, $5) "
            "ON CONFLICT (id) DO NOTHING;"
        );

        conexion.prepare("insertar_conexion", 
            "INSERT INTO conexiones_parques (atraccion_1_id, atraccion_2_id, tiempo_recorrer) "
            "VALUES ($1, $2, $3);"
        );

        // 1. Guardar todas las atracciones
        for (const auto& atraccion : lista_atracciones){
            if (atraccion.location.is_valid){
                transaccion.exec_prepared("insertar_atraccion",
                    atraccion.id, atraccion.name, atraccion.location.latitude, 
                    atraccion.location.longitude, atraccion.entityType
                );
            } else {
                transaccion.exec_prepared("insertar_atraccion", 
                    atraccion.id, atraccion.name, nullptr, 
                    nullptr, atraccion.entityType
                );
            }
        }

        // 2. LISTA MANUAL DE CONEXIONES (Escribe aquí los pares de atracciones que quieras conectar)
        std::vector<std::pair<std::string, std::string>> conexiones_manuales = {
            {"Adventure Isle", "La Cabane des Robinson"},
            {"Adventure Isle", "Pirates' Beach"},
            {"Alice's Curious Labyrinth", "Dumbo the Flying Elephant"},
            {"Alice's Curious Labyrinth", "Mad Hatter's Tea Cups"},
            {"Autopia, presented by Avis", "Disneyland Railroad Discoveryland Station"},
            {"Autopia, presented by Avis", "Star Tours: The Adventures Continue*"},
            {"Big Thunder Mountain", "Indiana Jones™ and the Temple of Peril"},
            {"Big Thunder Mountain", "Phantom Manor"},
            {"Big Thunder Mountain", "Thunder Mesa Riverboat Landing"},
            {"Blanche-Neige et les Sept Nains®", "Le Carrousel de Lancelot"},
            {"Blanche-Neige et les Sept Nains®", "Les Voyages de Pinocchio"},
            {"Buzz Lightyear Laser Blast", "La Galerie de la Belle au Bois Dormant"},
            {"Buzz Lightyear Laser Blast", "Orbitron®"},
            {"Casey Jr. – le Petit Train du Cirque", "\"it's a small world\""},
            {"Casey Jr. – le Petit Train du Cirque", "Le Pays des Contes de Fées, presented by Vittel"},
            {"Disneyland Railroad Discoveryland Station", "Autopia, presented by Avis"},
            {"Disneyland Railroad Fantasyland Station", "Le Pays des Contes de Fées, presented by Vittel"},
            {"Disneyland Railroad Frontierland Depot", "Frontierland Playground"},
            {"Disneyland Railroad Main Street Station", "Horse-Drawn Streetcars"},
            {"Dumbo the Flying Elephant", "Alice's Curious Labyrinth"},
            {"Dumbo the Flying Elephant", "Mickey’s PhilharMagic"},
            {"Frontierland Playground", "Disneyland Railroad Frontierland Depot"},
            {"Frontierland Playground", "Rustler Roundup Shootin' Gallery"},
            {"Horse-Drawn Streetcars", "Disneyland Railroad Main Street Station"},
            {"Horse-Drawn Streetcars", "Main Street Vehicles"},
            {"Indiana Jones™ and the Temple of Peril", "Big Thunder Mountain"},
            {"Indiana Jones™ and the Temple of Peril", "Pirates of the Caribbean"},
            {"\"it's a small world\"", "Casey Jr. – le Petit Train du Cirque"},
            {"\"it's a small world\"", "Mad Hatter's Tea Cups"},
            {"\"it's a small world\"", "Star Tours: The Adventures Continue*"},
            {"La Cabane des Robinson", "Adventure Isle"},
            {"La Cabane des Robinson", "Le Passage Enchanté d'Aladdin"},
            {"La Galerie de la Belle au Bois Dormant", "Buzz Lightyear Laser Blast"},
            {"La Galerie de la Belle au Bois Dormant", "La Tanière du Dragon"},
            {"La Galerie de la Belle au Bois Dormant", "Le Carrousel de Lancelot"},
            {"La Galerie de la Belle au Bois Dormant", "Main Street Vehicles"},
            {"La Galerie de la Belle au Bois Dormant", "Phantom Manor"},
            {"La Tanière du Dragon", "La Galerie de la Belle au Bois Dormant"},
            {"Le Carrousel de Lancelot", "Blanche-Neige et les Sept Nains®"},
            {"Le Carrousel de Lancelot", "La Galerie de la Belle au Bois Dormant"},
            {"Le Passage Enchanté d'Aladdin", "La Cabane des Robinson"},
            {"Le Pays des Contes de Fées, presented by Vittel", "Casey Jr. – le Petit Train du Cirque"},
            {"Le Pays des Contes de Fées, presented by Vittel", "Disneyland Railroad Fantasyland Station"},
            {"Les Mystères du Nautilus", "Star Tours: The Adventures Continue*"},
            {"Les Mystères du Nautilus", "Star Wars Hyperspace Mountain"},
            {"Les Voyages de Pinocchio", "Blanche-Neige et les Sept Nains®"},
            {"Les Voyages de Pinocchio", "Peter Pan's Flight"},
            {"Mad Hatter's Tea Cups", "Alice's Curious Labyrinth"},
            {"Mad Hatter's Tea Cups", "\"it's a small world\""},
            {"Main Street Vehicles", "Horse-Drawn Streetcars"},
            {"Main Street Vehicles", "La Galerie de la Belle au Bois Dormant"},
            {"Mickey’s PhilharMagic", "Dumbo the Flying Elephant"},
            {"Mickey’s PhilharMagic", "Peter Pan's Flight"},
            {"Orbitron®", "Buzz Lightyear Laser Blast"},
            {"Orbitron®", "Star Wars Hyperspace Mountain"},
            {"Peter Pan's Flight", "Les Voyages de Pinocchio"},
            {"Peter Pan's Flight", "Mickey’s PhilharMagic"},
            {"Peter Pan's Flight", "Pirates of the Caribbean"},
            {"Phantom Manor", "Big Thunder Mountain"},
            {"Phantom Manor", "La Galerie de la Belle au Bois Dormant"},
            {"Pirate Galleon", "Pirates' Beach"},
            {"Pirate Galleon", "Pirates of the Caribbean"},
            {"Pirates' Beach", "Adventure Isle"},
            {"Pirates' Beach", "Pirate Galleon"},
            {"Pirates of the Caribbean", "Indiana Jones™ and the Temple of Peril"},
            {"Pirates of the Caribbean", "Peter Pan's Flight"},
            {"Pirates of the Caribbean", "Pirate Galleon"},
            {"Rustler Roundup Shootin' Gallery", "Frontierland Playground"},
            {"Rustler Roundup Shootin' Gallery", "Thunder Mesa Riverboat Landing"},
            {"Star Tours: The Adventures Continue*", "Autopia, presented by Avis"},
            {"Star Tours: The Adventures Continue*", "\"it's a small world\""},
            {"Star Tours: The Adventures Continue*", "Les Mystères du Nautilus"},
            {"Star Wars Hyperspace Mountain", "Les Mystères du Nautilus"},
            {"Star Wars Hyperspace Mountain", "Orbitron®"},
            {"Thunder Mesa Riverboat Landing", "Big Thunder Mountain"},
            {"Thunder Mesa Riverboat Landing", "Rustler Roundup Shootin' Gallery"}
        };

        // 3. Procesar e insertar las conexiones manuales
        for (const auto& par : conexiones_manuales) {
            std::string nombre_a = par.first;
            std::string nombre_b = par.second;

            // Verificamos que ambas atracciones existan en el mapa cargado de la API
            if (mapa_por_nombre.find(nombre_a) != mapa_por_nombre.end() && 
                mapa_por_nombre.find(nombre_b) != mapa_por_nombre.end()) {
                
                Atraction atr_a = mapa_por_nombre[nombre_a];
                Atraction atr_b = mapa_por_nombre[nombre_b];

                int tiempo = 2; // Valor por defecto si no tienen coordenadas
                if (atr_a.location.is_valid && atr_b.location.is_valid) {
                    double distancia = calcular_distancia_metros(
                        atr_a.location.latitude, atr_a.location.longitude,
                        atr_b.location.latitude, atr_b.location.longitude
                    );
                    tiempo = calcular_tiempo_caminata(distancia);
                }

                // Insertar en ambas direcciones (ida y vuelta para que el grafo sea bidireccional)
                transaccion.exec_prepared("insertar_conexion", atr_a.id, atr_b.id, tiempo);
                transaccion.exec_prepared("insertar_conexion", atr_b.id, atr_a.id, tiempo);
            } else {
                std::cerr << "Advertencia: No se encontró alguna de las atracciones en el JSON: " 
                          << nombre_a << " o " << nombre_b << "\n";
            }
        }

        transaccion.commit();
        std::cout << "¡Atracciones y conexiones manuales guardadas exitosamente en la base de datos!\n";

    } catch (const std::exception &e){
        std::cerr << "Error en la base de datos: " << e.what() << "\n";
        return 1;
    }

    curl_easy_cleanup(curl);
    free(response.string);

    return 0;
}

size_t write_chunk(void *data, size_t size, size_t nmemb, void *userdata){
    size_t real_size = size * nmemb;
    Response *response = (Response *) userdata;

    char *ptr = (char *) realloc(response->string, response->size + real_size + 1);
    if(ptr == NULL){
        return CURL_WRITEFUNC_ERROR;
    }
    response->string = ptr;
    memcpy(&(response->string[response->size]), data, real_size);
    response->size += real_size;
    response->string[response->size] = 0;

    return real_size;
}