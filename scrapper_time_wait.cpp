#include <iostream>
#include <ctime>
#include <iomanip>
#include <sstream>
#include <string>
#include <curl/curl.h>
#include <cstring>
#include <nlohmann/json.hpp>
#include <pqxx/pqxx>

using json = nlohmann::json;

struct Day {
    std::string date;
    int mean;
};

struct Wait_time {
    std::string id;
    std::vector<Day> day;
};

void from_json(const json& j, Day& e) {
    j.at("date").get_to(e.date);
    if (j.contains("standby") && !j.at("standby").is_null() && j.at("standby").contains("mean")) {
        j.at("standby").at("mean").get_to(e.mean);
    } else {
        e.mean = 0;
    }
}

void from_json(const json& j, Wait_time& e) {
    j.at("id").get_to(e.id);
    j.at("days").get_to(e.day);
}

typedef struct {
    char *string;
    size_t size;
} Response;

size_t write_chunk(void *data, size_t size, size_t nmemb, void *userdata);

std::string obtener_fecha(int dias_atras = 0){
    std::time_t tiempo_actual = std::time(nullptr);

    tiempo_actual -= (dias_atras*86400);

    std::tm* fecha_local = std::localtime(&tiempo_actual);
    std::ostringstream ss;
    ss << std::put_time(fecha_local, "%Y-%m-%d");
    return ss.str();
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

    std::string hoy = obtener_fecha(0);       
    std::string hace_6_dias = obtener_fecha(5); 

    std::string url = "https://api.themeparks.wiki/v1/entity/dae968d5-630d-4719-8b06-3d107e944401/history/daily?from=" + hace_6_dias + "&to=" + hoy;
    curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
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

        std::vector<Wait_time> tiempos_espera;

        for(const auto& item : parse_json["entities"]) {
            if (item.contains("entityType") && item.at("entityType") == "ATTRACTION") {
                tiempos_espera.push_back(item.get<Wait_time>());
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

        transaccion.exec("CREATE TABLE IF NOT EXISTS tiempos_espera ("
                         "id SERIAL PRIMARY KEY, "
                         "atraccion_id VARCHAR(255) NOT NULL, "
                         "tiempo_espera_minutos INT NOT NULL, "
                         "dia DATE NOT NULL, "
                         "CONSTRAINT fk_atraccion "
                         "FOREIGN KEY (atraccion_id) "
                         "REFERENCES atracciones(id) "
                         "ON DELETE CASCADE"
                         ");"
        );

        conexion.prepare("insertar", 
            "INSERT INTO tiempos_espera (atraccion_id, tiempo_espera_minutos, dia) "
            "VALUES ($1, $2, $3);"
        );

        for (const auto& atraccion : tiempos_espera){
            for (const auto& day : atraccion.day){
                transaccion.exec_prepared("insertar",
                atraccion.id, day.mean, day.date 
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