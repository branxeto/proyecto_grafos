#include <iostream>
#include <curl/curl.h>
#include <cstring>
#include <nlohmann/json.hpp>
#include <pqxx/pqxx>

using json = nlohmann::json;
struct Location {
    double longitude = 0.0;
    double latitude = 0.0;
    bool is_valid = false; // Para saber si la API retorno un null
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
    // Promedio de caminata: 80 metros por minuto
    double minutos = metros / 80.0;
    return std::max(1, static_cast<int>(std::round(minutos))); // Mínimo 1 minuto
}


int main(void){
    CURL *curl = curl_easy_init(); // file network handler
    CURLcode result;

    if(curl == NULL){
        std::cerr << "HTTP request fail";
        return -1;
    }

    Response response;
    response.string = (char *) malloc(1); // malloc crea el espacio en memoria
    response.size = 0;

    curl_easy_setopt(curl, CURLOPT_URL, "https://api.themeparks.wiki/v1/entity/dae968d5-630d-4719-8b06-3d107e944401/children");
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_chunk);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, (void *) &response);

    result = curl_easy_perform(curl);

    if (result != CURLE_OK){
        std::cerr << "Error:" <<curl_easy_strerror(result) << "\n";
        return -1;
    }

    //printf("%s\n", response.string);

    try {
        json parse_json = json::parse(response.string);
        std::cout << parse_json.dump() << std::endl;

        std::vector<Atraction> lista_atracciones;

        for(const auto& item : parse_json["children"]) {
            if (item.contains("entityType") && item.at("entityType") == "ATTRACTION") {
                lista_atracciones.push_back(item.get<Atraction>());
            }
        }



        pqxx::connection conexion("dbname=parque_atracciones user=usuario password=usuario host=127.0.0.1 port=5432");
        if(conexion.is_open()){
            std::cout << "Conexino a base de datos exitosa" << std::endl;
        } else {
            std::cerr << "Error: No se pudo conectar.\n";
            return 1; 
        }
        pqxx::work transaccion(conexion);

        transaccion.exec("CREATE TABLE IF NOT EXISTS atracciones ("
                         "id VARCHAR(255) PRIMARY KEY, "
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

        conexion.prepare("insertar", 
            "INSERT INTO atracciones (id, nombre, latitud, longitud, entityType) "
            "VALUES ($1, $2, $3, $4, $5) "
            "ON CONFLICT (id) DO NOTHING;"
        );

        conexion.prepare("insertar_conexion", 
            "INSERT INTO conexiones_parques (atraccion_1_id, atraccion_2_id, tiempo_recorrer) "
            "VALUES ($1, $2, $3);"
        );

        for (size_t i = 0; i < lista_atracciones.size(); ++i) {
            if (!lista_atracciones[i].location.is_valid) continue;

            for (size_t j = i + 1; j < lista_atracciones.size(); ++j) {
                if (!lista_atracciones[j].location.is_valid) continue;

                double distancia = calcular_distancia_metros(
                    lista_atracciones[i].location.latitude, lista_atracciones[i].location.longitude,
                    lista_atracciones[j].location.latitude, lista_atracciones[j].location.longitude
                );

                if (distancia <= 350.0) { // Umbral de cercanía en metros para considerar camino directo
                    int tiempo = calcular_tiempo_caminata(distancia);

                    // Insertar en ambas direcciones (ida y vuelta)
                    transaccion.exec_prepared("insertar_conexion",
                        lista_atracciones[i].id, lista_atracciones[j].id, tiempo
                    );
                    transaccion.exec_prepared("insertar_conexion",
                        lista_atracciones[j].id, lista_atracciones[i].id, tiempo
                    );
                }
            }
        }

        transaccion.commit();
        std::cout << "¡Todos los datos guardados en la base de datos!\n";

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
        // return 0;
        return CURL_WRITEFUNC_ERROR;
    }
    response->string = ptr;
    memcpy(&(response->string[response->size]), data, real_size);
    response->size += real_size;
    response->string[response->size] = 0;

    return real_size;
}