// Optional CPU worker for guided.py. Uses the public Open Image Denoise 2 API.
// stdin contains three tightly packed native float RGBA passes. stdout is one.
#include <OpenImageDenoise/oidn.hpp>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

static size_t number(const char *text, long limit) {
    char *end = nullptr;
    long value = std::strtol(text, &end, 10);
    if (end == text || *end || value < 1 || value > limit)
        throw std::runtime_error("Invalid dimension or thread count");
    return static_cast<size_t>(value);
}

int main(int argc, char **argv) try {
    static_assert(sizeof(float) == 4, "Requires 32-bit floats");
    if (argc != 4) throw std::runtime_error("Usage: denoise_hdr width height threads");
    const auto width = number(argv[1], 65536);
    const auto height = number(argv[2], 65536);
    const auto threads = number(argv[3], 1024);
    if (width > 64000000 / height) throw std::runtime_error("Over 64 megapixels");
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    const auto count = width * height * 4;
    const auto bytes = static_cast<std::streamsize>(count * sizeof(float));
    std::vector<float> pixels[3];
    for (auto &pass : pixels) {
        pass.resize(count);
        if (!std::cin.read(reinterpret_cast<char *>(pass.data()), bytes))
            throw std::runtime_error("Incomplete color, albedo or normal pass");
        for (float value : pass)
            if (!std::isfinite(value)) throw std::runtime_error("Nonfinite input");
    }
    if (std::cin.peek() != std::char_traits<char>::eof())
        throw std::runtime_error("Unexpected trailing data");
    auto device = oidn::newDevice(oidn::DeviceType::CPU);
    if (!device) throw std::runtime_error("No Open Image Denoise CPU device");
    auto check = [&] {
        const char *message = nullptr;
        if (device.getError(message) != oidn::Error::None)
            throw std::runtime_error(message ? message : "Open Image Denoise error");
    };
    device.set("numThreads", static_cast<int>(threads));
    device.commit();
    check();
    auto result = pixels[0];
    auto filter = device.newFilter("RT");
    check();
    if (!filter) throw std::runtime_error("RT filter unavailable");
    auto bind = [&](const char *name, float *data) {
        filter.setImage(name, data, oidn::Format::Float3, width, height, 0,
                        4 * sizeof(float), width * 4 * sizeof(float));
    };
    bind("color", pixels[0].data());
    bind("albedo", pixels[1].data());
    bind("normal", pixels[2].data());
    bind("output", result.data());
    filter.set("hdr", true);
    filter.set("cleanAux", false);
    filter.commit();
    check();
    filter.execute();
    check();
    for (float value : result)
        if (!std::isfinite(value)) throw std::runtime_error("Nonfinite output");
    std::cout.write(reinterpret_cast<const char *>(result.data()), bytes);
    return std::cout.flush() ? 0 : 1;
} catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
}
