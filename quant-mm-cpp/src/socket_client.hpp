#pragma once

#include <cstdint>
#include <string>

namespace mm {

class HttpClient {
public:
    HttpClient(std::string host, uint16_t port, std::string api_key);

    std::string get(const std::string& path);
    std::string post(const std::string& path, const std::string& body);
    std::string del(const std::string& path);

private:
    std::string request(const std::string& method, const std::string& path,
                        const std::string& body);

    std::string host_;
    uint16_t port_;
    std::string api_key_;
};

std::string extract_string(const std::string& json, const std::string& key);
double extract_number(const std::string& json, const std::string& key);
uint64_t extract_uint(const std::string& json, const std::string& key);

}
