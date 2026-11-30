#include "sky.hpp"
#include "game.hpp"

#include <cmath>
#include <numbers>

namespace diner {
namespace {
constexpr float pi = std::numbers::pi_v<float>;
constexpr float twilight = 8.f;

Vector2 orbit(Rectangle r, float phase) {
    return {r.x + r.width * (.19f + .62f * phase),
            r.y + r.height * (.60f - .38f * std::sin(pi * phase))};
}

void sun(Vector2 pos, float alpha) {
    DrawCircleGradient(static_cast<int>(pos.x), static_cast<int>(pos.y), 33, Fade({255, 190, 83, 255}, .65f * alpha), BLANK);
    DrawCircleV(pos, 19, Fade({255, 207, 108, 255}, alpha));
    DrawCircleV({pos.x - 3, pos.y - 3}, 13, Fade({255, 237, 163, 255}, alpha));
    for (int i = 0; i < 8; ++i) {
        const float a = i * pi / 4;
        const Vector2 ray{std::cos(a), std::sin(a)};
        DrawLineEx({pos.x + ray.x * 24, pos.y + ray.y * 24},
                   {pos.x + ray.x * 29, pos.y + ray.y * 29}, 2.4f, Fade({255, 216, 121, 255}, alpha));
    }
}

void moon(Vector2 pos, Color sky, float alpha) {
    DrawCircleGradient(static_cast<int>(pos.x), static_cast<int>(pos.y), 31, Fade({150, 194, 247, 255}, .44f * alpha), BLANK);
    DrawCircleV(pos, 19, Fade({219, 231, 255, 255}, alpha));
    DrawCircleV({pos.x + 8, pos.y - 5}, 16, sky);
    DrawCircleV({pos.x - 8, pos.y + 7}, 2.5f, Fade({166, 187, 222, 255}, alpha));
}
}

float nightAmount(float elapsed) {
    return smooth((elapsed - (daySeconds - twilight)) / (twilight * 2));
}

void drawSky(Rectangle window, float elapsed) {
    const float night = nightAmount(elapsed);
    const float dusk = 4 * night * (1 - night);
    const Color sky = mix(mix({105, 164, 197, 255}, {28, 34, 68, 255}, night), {145, 101, 140, 255}, dusk * .55f);
    DrawRectangleRounded(window, .78f, 20, sky);
    if (night > 0) {
        for (int i = 0; i < 33; ++i) {
            const float x = window.x + 32 + (i * 61) % (static_cast<int>(window.width) - 64);
            const float y = window.y + 24 + (i * 43 + 13) % (static_cast<int>(window.height) / 2);
            const auto light = Fade({226, 233, 253, 255}, night * (.42f + .13f * (i % 4)));
            DrawCircleV({x, y}, i % 6 ? 1.4f : 2.3f, light);
        }
        moon(orbit(window, unit((elapsed - daySeconds) / nightSeconds)), sky, night);
    }
    if (night < 1)
        sun(orbit(window, unit(elapsed / daySeconds)), 1 - night);
    const auto horizon = Fade(mix({241, 182, 132, 255}, {132, 139, 200, 255}, night), .35f);
    const int x = static_cast<int>(window.x + window.width / 2);
    const int y = static_cast<int>(window.y + window.height - 39);
    DrawEllipse(x, y, window.width * .40f, 11, horizon);
    DrawEllipse(x - 28, y + 14, window.width * .22f, 5, horizon);
}
}
