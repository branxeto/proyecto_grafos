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

        conexion.prepare("insertar", 
            "INSERT INTO atracciones (id, nombre, latitud, longitud, entityType) "
            "VALUES ($1, $2, $3, $4, $5) "
            "ON CONFLICT (id) DO NOTHING;"
        );

        for (const auto& atraccion : lista_atracciones){
            if (atraccion.location.is_valid){
                transaccion.exec_prepared("insertar",
                atraccion.id, atraccion.name,atraccion.location.latitude, 
                atraccion.location.longitude,  atraccion.entityType
                );
            } else {
                transaccion.exec_prepared("insertar", 
                    atraccion.id, atraccion.name, nullptr, 
                    nullptr, atraccion.entityType
                );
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