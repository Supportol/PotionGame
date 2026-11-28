#include "view.hpp"

#include <rlgl.h>
#include <algorithm>
#include <cmath>
#include <numbers>
#include <string>

namespace diner {
namespace {

constexpr Color ink{15, 12, 24, 255};
constexpr float tau = 2 * std::numbers::pi_v<float>;

float readableSize(float size) {
    // Give small labels the largest boost while preserving headline hierarchy.
    return size + std::clamp(8.f - (size - 14.f) * .25f, 0.f, 8.f);
}

void ellipse(Vector2 p, float w, float h, Color c) {
    DrawEllipse(static_cast<int>(p.x), static_cast<int>(p.y), w, h, c);
}
void ellipseLine(Vector2 p, float w, float h, Color c) {
    DrawEllipseLines(static_cast<int>(p.x), static_cast<int>(p.y), w, h, c);
}
void bar(Vector2 p, float w, float h, float angle, Color c) {
    DrawRectanglePro({p.x, p.y, w, h}, {w / 2, h / 2}, angle, c);
}
void triangle(Vector2 a, Vector2 b, Vector2 c, Color color) {
    const float cross = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    if (cross > 0)
        std::swap(b, c);
    DrawTriangle(a, b, c, color);
}
void star(Vector2 p, float size, Color color, float angle = 0) {
    bar(p, size * 2, size * .33f, angle + 45, color);
    bar(p, size * 2, size * .33f, angle - 45, color);
    DrawCircleV(p, size * .34f, Fade(WHITE, color.a / 255.f));
}

} // namespace

Canvas fitCanvas(int screenWidth, int screenHeight) {
    const float scale = std::max(.001f, std::min(screenWidth / float(width), screenHeight / float(height)));
    return {{(screenWidth - width * scale) / 2, (screenHeight - height * scale) / 2}, scale};
}

Vector2 Canvas::design(Vector2 point) const { return {(point.x - offset.x) / scale, (point.y - offset.y) / scale}; }

View::View(Game& game, Art& art) : g_(game), art_(art) {}

std::optional<Hit> View::hit(Vector2 position) const {
    const auto hit = std::find_if(hits_.rbegin(), hits_.rend(),
        [position](const Hit& item) { return contains(item.rect, position); });
    return hit == hits_.rend() ? std::nullopt : std::optional(*hit);
}

void View::registerHit(Rectangle rect, Action action, int index) {
    if (keepHits_)
        hits_.push_back({rect, action, index});
}

void View::pointerMoved(Vector2 old) {
    if (std::hypot(g_.pointer.x - old.x, g_.pointer.y - old.y) < 1)
        return;
    const auto next = hit(g_.pointer);
    if (next && next->action != Action::Ingredient && next->action != Action::Tray &&
        (!lastHover_ || lastHover_->action != next->action || lastHover_->index != next->index))
        g_.cue(SoundCue::Tick, .24f);
    lastHover_ = next;
}

void View::click(Vector2 position) {
    clickAt_ = position;
    clickScreen_ = g_.screen;
    clickAdmin_ = g_.admin;
    clickTime_ = .24f;
}

void View::label(std::string_view text, float x, float y, float size, Color color, Align align, bool bold,
                 bool shadow, float maxWidth) const {
    const std::string utf8(text);
    const Font font = bold ? art_.bold : art_.font;
    size = readableSize(size);
    float spacing = size * .025f;
    float len = MeasureTextEx(font, utf8.c_str(), size, spacing).x;
    if (maxWidth > 0 && len > maxWidth) {
        const float fit = maxWidth / len;
        size *= fit;
        spacing *= fit;
        len = MeasureTextEx(font, utf8.c_str(), size, spacing).x;
    }
    const Vector2 at{x - (align == Align::Center ? len / 2 : align == Align::Right ? len : 0), y - size / 2};
    if (shadow)
        DrawTextEx(font, utf8.c_str(), {at.x + 2, at.y + 2}, size, spacing, Fade(ink, color.a / 255.f * .9f));
    DrawTextEx(font, utf8.c_str(), at, size, spacing, color);
}

void View::panel(Rectangle r, Color fill, Color border, float alpha, bool shadow) const {
    const float curve = std::min(.44f, 30.f / std::min(r.width, r.height));
    if (shadow) {
        Rectangle lower = r;
        lower.y += 6;
        DrawRectangleRounded(lower, curve, 8, Fade(BLACK, .34f * alpha));
    }
    DrawRectangleRounded(r, curve, 8, Fade(border, alpha));
    DrawRectangleRounded({r.x + 2, r.y + 2, r.width - 4, r.height - 4}, curve, 8, Fade(fill, alpha));
    if (r.height > 74)
        DrawRectangleRounded({r.x + 12, r.y + 6, r.width - 24, 5}, .9f, 5, Fade(WHITE, .063f * alpha));
}

void View::button(Rectangle r, std::string_view title, Action action, int index, bool enabled,
                  bool active, std::string_view detail, Color color, float size, float impulse, float opacity) {
    if (enabled && action != Action::None)
        registerHit(r, action, index);
    const auto anim = animate(action, index, r, enabled, active, impulse);
    const float hover = easeOut(anim.hover);
    const float k = 1 + (.028f * hover - .059f * anim.press) * g_.motion();
    r = {r.x + r.width * (1 - k) / 2, r.y + r.height * (1 - k) / 2 + (4 * anim.press - 4 * hover) * g_.motion(),
         r.width * k, r.height * k};
    const auto cx = r.x + r.width / 2, cy = r.y + r.height / 2;
    const auto base = enabled ? mix(color, gold, .04f + .2f * anim.active + .10f * hover + .1f * anim.press)
                              : mix({45, 41, 58, 255}, color, .48f * anim.press);
    glow({cx, cy}, r.width * 1.52f, r.height * 2.12f, gold, opacity * (.19f * hover + .16f * anim.active + .26f * anim.press));
    const Color border = mix(mix(base, ink, .3f), gold, std::max({anim.active * .65f, hover * .76f, anim.press * .58f}));
    panel(r, base, border, opacity);
    label(title, cx, cy - (detail.empty() ? 0 : 13), size, Fade(enabled ? textColor : muted, opacity),
          Align::Center, true, true, r.width - 18);
    if (!detail.empty())
        label(detail, cx, cy + 23, 16, Fade(textColor, opacity), Align::Center, false, true, r.width - 24);
}

View::Control View::animate(Action action, int index, Rectangle rect, bool enabled, bool active, float impulse) {
    auto& anim = controls_[{g_.screen, action, index}];
    const bool over = keepHits_ && enabled && contains(rect, g_.pointer) && (!g_.admin || action == Action::Admin);
    anim.hover = toward(anim.hover, over ? 1.f : 0.f, 17, dt_);
    const float press = over && pressed ? 1.f : impulse;
    anim.press = toward(anim.press, press, press > anim.press ? 36.f : 12.f, dt_);
    anim.active = toward(anim.active, active ? 1.f : 0.f, 13, dt_);
    return anim;
}

float View::animateValue(Action action, float value) {
    auto item = values_.try_emplace(action, value).first;
    item->second = toward(item->second, value, 21, dt_);
    return item->second;
}

Rectangle View::enter(Rectangle rect, int order) const {
    const float t = easeOut((contentAge_ - std::min(order, 6) * .022f) / .22f);
    rect.y += (1 - t) * 30 * g_.motion();
    return rect;
}

void View::movingBottle(int index, Vector2 at, float scale, float opacity, float angle) const {
    rlPushMatrix();
    rlTranslatef(at.x, at.y, 0);
    rlRotatef(angle, 0, 0, 1);
    bottle(index, {}, scale, opacity, true);
    rlPopMatrix();
}

void View::imageFit(Texture2D texture, Vector2 at, float w, float h, Color tint, float rotation) const {
    if (!texture.id)
        return;
    const float factor = std::min(w / texture.width, h / texture.height);
    w = texture.width * factor;
    h = texture.height * factor;
    DrawTexturePro(texture, {0, 0, float(texture.width), float(texture.height)}, {at.x, at.y, w, h}, {w / 2, h / 2}, rotation, tint);
}

void View::glow(Vector2 at, float w, float h, Color color, float opacity) const {
    if (opacity > .004f && art_.glow.id)
        DrawTexturePro(art_.glow, {0, 0, float(art_.glow.width), float(art_.glow.height)},
                       {at.x - w / 2, at.y - h / 2, w, h}, {}, 0, Fade(color, unit(opacity)));
}

void View::heart(Vector2 at, float r, Color c) const {
    DrawCircleV({at.x - r * .46f, at.y - r * .20f}, r * .53f, c);
    DrawCircleV({at.x + r * .46f, at.y - r * .20f}, r * .53f, c);
    triangle({at.x - r, at.y}, {at.x + r, at.y}, {at.x, at.y + r}, c);
}

void View::coin(Vector2 at, float r, float scale) const {
    ellipse(at, r * scale, r, {157, 104, 39, 255});
    ellipse(at, r * scale * .77f, r * .78f, gold);
    bar(at, r * .30f * scale, r, 0, {172, 116, 40, 255});
}

void View::hourglass(Vector2 p, float s, Color color, float fill) const {
    const Color glass = Fade(color, .46f);
    bar({p.x, p.y - 13 * s}, 22 * s, 3 * s, 0, color);
    bar({p.x, p.y + 13 * s}, 22 * s, 3 * s, 0, color);
    triangle({p.x - 9 * s, p.y - 12 * s}, {p.x + 9 * s, p.y - 12 * s}, p, glass);
    triangle({p.x - 9 * s, p.y + 12 * s}, {p.x + 9 * s, p.y + 12 * s}, p, glass);
    triangle({p.x - 7 * s * fill, p.y - 9 * s}, {p.x + 7 * s * fill, p.y - 9 * s}, p, gold);
    triangle({p.x - 7 * s, p.y + 10 * s}, {p.x + 7 * s, p.y + 10 * s}, {p.x, p.y + s * (2 + 8 * fill)}, gold);
}

void View::shield(Vector2 p, float s, Color color) const {
    bar({p.x, p.y - 3 * s}, 23 * s, 15 * s, 0, color);
    triangle({p.x - 11.5f * s, p.y + 4 * s}, {p.x + 11.5f * s, p.y + 4 * s}, {p.x, p.y + 15 * s}, color);
    bar({p.x, p.y + 1 * s}, 3 * s, 17 * s, 0, Fade(WHITE, .7f));
}

void View::ingredient(int i, Vector2 p, float s, Color background, float alpha) const {
    if (art_.ingredientIcons[i].id) {
        imageFit(art_.ingredientIcons[i], p, 48 * s, 48 * s, Fade(WHITE, alpha));
        return;
    }
    const Color c = Fade(ingredients[i].color, alpha);
    const Color light = Fade(mix(ingredients[i].color, WHITE, .65f), alpha);
    const auto at = [p, s](float x, float y) { return Vector2{p.x + x * s, p.y + y * s}; };
    switch (i) {
    case 0:
        bar(at(0, 18), 7 * s, 15 * s, 0, Fade({154, 93, 64, 255}, alpha));
        DrawCircleV(p, 16 * s, c);
        DrawCircleV(at(6, -5), 4 * s, light);
        break;
    case 1:
        bar(p, 26 * s, 26 * s, 45, c);
        bar(at(-4, -4), 9 * s, 9 * s, 45, light);
        break;
    case 2: {
        DrawRectangleRounded({p.x - 18 * s, p.y - 8 * s, 36 * s, 16 * s}, .9f, 8, c);
        DrawLineEx(at(-11, 3), at(11, -3), 2.4f * s, Fade({43, 133, 75, 255}, alpha));
        break;
    }
    case 3:
        DrawCircleV(p, 15 * s, c);
        DrawCircleV(at(7, -4), 11 * s, background);
        break;
    case 4:
        triangle(at(-17, 9), at(17, 9), at(0, -15), c);
        triangle(at(0, -15), at(7, 9), at(17, 9), light);
        break;
    case 5:
        ellipse(p, 15 * s, 12 * s, c);
        DrawCircleV(at(-5, -4), 3.5f * s, light);
        break;
    case 6:
        DrawCircleV(p, 15 * s, c);
        DrawCircleV(at(-6, -3), 3.5f * s, light);
        DrawCircleV(at(6, 4), 2.5f * s, light);
        break;
    case 7:
        star(p, 15 * s, c);
        break;
    case 8:
        ellipse(p, 9 * s, 14 * s, c);
        DrawCircleV(at(-3, -5), 3.2f * s, light);
        break;
    case 9:
        bar(p, 13 * s, 38 * s, 29, c);
        DrawLineEx(at(9, -18), at(-11, 19), 2 * s, light);
        DrawLineEx(at(-2, -3), at(-8, -6), 2 * s, light);
        break;
    case 10:
        triangle(at(-12, 0), at(12, 0), at(0, -22), c);
        DrawCircleV(at(0, 4), 13 * s, c);
        DrawCircleV(at(-5, 2), 4 * s, light);
        break;
    case 11:
        bar(p, 27 * s, 27 * s, 45, Fade({36, 25, 61, 255}, alpha));
        bar(p, 19 * s, 19 * s, 45, c);
        DrawCircleV(at(4, -4), 4 * s, light);
        break;
    case 12:
        glow(p, 53 * s, 53 * s, gold, alpha * .6f);
        star(p, 12 * s, light);
        for (int n = 0; n < 7; ++n)
            DrawCircleV(at(std::cos(n * tau / 7) * 19, std::sin(n * tau / 7) * 19), 2.3f * s, c);
        break;
    }
}

void View::bottle(int index, Vector2 p, float s, float alpha, bool lit) const {
    const Color color = index >= 0 ? potions[index].color : Color{128, 131, 155, 255};
    if (lit && index >= 0)
        glow(p, 142 * s, 122 * s, color, alpha * (.35f + .06f * std::sin(g_.clock * 4)));
    const auto texture = index >= 0 ? art_.bottles[index] : art_.emptyBottle;
    if (texture.id) {
        imageFit(texture, p, 82 * s, 88 * s, Fade(WHITE, alpha));
        return;
    }
    const bool full = index >= 0;
    const bool fancy = full && potions[index].tier > 1;
    const Color glass = Fade({190, 211, 240, 255}, alpha * (full ? .27f : .16f));
    const Color edge = Fade({206, 226, 236, 255}, alpha * (full ? .76f : .43f));
    const float w = (fancy ? 27.f : 23.f) * s;
    const Vector2 body{p.x, p.y + 9 * s};
    ellipse({p.x, p.y + 34 * s}, w, 5 * s, Fade(BLACK, .31f * alpha));
    ellipse(body, w, 27 * s, glass);
    if (full) {
        ellipse({p.x, p.y + 17 * s}, w - 4 * s, 16 * s, Fade(mix(color, ink, .26f), alpha));
        bar({p.x, p.y + 12 * s}, 2 * w - 8 * s, 18 * s, 0, Fade(color, .93f * alpha));
        const float wave = std::sin(g_.clock * 3.2f + index) * 1.4f * s;
        ellipse({p.x, p.y + 3 * s + wave}, w - 4 * s, 5 * s, Fade(mix(color, WHITE, .44f), alpha));
        for (int j = 0; j < (fancy ? 4 : 2); ++j) {
            const float phase = std::fmod(g_.clock * (13 + j) + j * 7, 25.f);
            DrawCircleLinesV({p.x + (j * 7 - 10) * s, p.y + (28 - phase) * s},
                             (1.6f + j * .3f) * s, Fade(WHITE, alpha * .41f));
        }
        if (fancy)
            star({p.x, p.y + 14 * s}, 6 * s, Fade(gold, .9f * alpha));
    }
    ellipseLine(body, w, 27 * s, edge);
    bar({p.x, p.y - 16 * s}, 17 * s, 19 * s, 0, edge);
    bar({p.x, p.y - 16 * s}, 14 * s, 18 * s, 0, Fade({57, 54, 74, 255}, .85f * alpha));
    bar({p.x, p.y - 24 * s}, 23 * s, 6 * s, 0, Fade(fancy ? gold : edge, alpha));
    bar({p.x, p.y - 32 * s}, 20 * s, 11 * s, 0, Fade({151, 106, 71, 255}, alpha));
    bar({p.x - 11 * s, p.y + 3 * s}, 3 * s, 22 * s, 16, Fade(WHITE, .65f * alpha));
}

void View::portrait(int index, Vector2 p, float size, float phase, float alpha, int bossArt) const {
    p.y += std::sin(phase) * size * .025f;
    if (bossArt >= 0) {
        glow(p, size * 1.45f, size * 1.32f, {221, 92, 172, 255}, .4f * alpha);
        imageFit(art_.bosses[bossArt].texture, p, size * 1.26f, size, Fade(WHITE, alpha));
        return;
    }
    if (art_.portraits[index].id) {
        imageFit(art_.portraits[index], p, size * 1.12f, size, Fade(WHITE, alpha), std::sin(phase * .67f) * 2.6f);
        return;
    }
    const auto& guest = species[index];
    const auto skin = Fade(guest.skin, alpha);
    const auto accent = Fade(guest.accent, alpha);
    const float r = size * .29f;
    ellipse({p.x, p.y + r * 1.22f}, r * 1.11f, 5, Fade(BLACK, .4f * alpha));
    if (index == 3) {
        ellipse({p.x, p.y - r * .52f}, r * 1.38f, r * .66f, accent);
        for (int i : {-1, 0, 1})
            DrawCircleV({p.x + i * r * .64f, p.y - r * (.71f - std::abs(i) * .26f)}, r * .15f, Fade(textColor, alpha));
    } else if (index == 5) {
        for (float side : {-1.f, 1.f})
            triangle({p.x + side * r * .57f, p.y - r * .46f}, {p.x + side * r * 1.14f, p.y - r * .53f},
                     {p.x + side * r, p.y - r * 1.48f}, accent);
    } else if (index == 7) {
        glow(p, size * 1.35f, size * 1.35f, guest.skin, .65f * alpha);
        triangle({p.x - r, p.y}, {p.x + r, p.y + r * 1.15f}, {p.x - r, p.y + r * .81f}, accent);
    } else if (index == 8) {
        ellipse(p, r * 1.08f, r * 1.23f, accent);
        triangle({p.x + r * .3f, p.y + r * .62f}, {p.x + r * 1.02f, p.y + r * .58f},
                 {p.x + r * 1.32f, p.y + r * 1.40f}, accent);
    }
    ellipse({p.x, p.y + (index == 3 ? r * .14f : 0)}, r * .84f, r * .8f, skin);
    for (float side : {-1.f, 1.f}) {
        DrawCircleV({p.x + r * .34f * side, p.y + 1}, r * .17f, Fade(WHITE, alpha));
        DrawCircleV({p.x + r * .34f * side + 1, p.y + 2}, r * .086f, Fade(ink, alpha));
        ellipse({p.x + r * .59f * side, p.y + r * .3f}, r * .15f, r * .07f, Fade({235, 123, 146, 255}, .6f * alpha));
    }
    DrawEllipseLines(static_cast<int>(p.x), static_cast<int>(p.y + r * .44f), r * .12f, r * .074f, Fade(ink, alpha));
}

void View::cauldron(Vector2 at, float s, const Cauldron& pot, float t) const {
    const bool active = !pot.contents.empty() || pot.ready >= 0 || pot.brew > 0;
    const float heat = pot.brew > 0 ? unit(1 - pot.brew / brewTime) : 0;
    const Color mixed{static_cast<unsigned char>(pot.tint[0]), static_cast<unsigned char>(pot.tint[1]),
                      static_cast<unsigned char>(pot.tint[2]), 255};
    const Color liquid = mix(mixed, {255, 220, 165, 255}, heat * .5f);
    const auto p = [at, s](float x, float y) { return Vector2{at.x + x * s, at.y + y * s}; };
    glow(p(0, 68), 315 * s, 105 * s, BLACK, .62f);
    if (active)
        glow(p(0, -35), (346 + heat * 145) * s, 255 * s, liquid, .38f + .22f * heat);
    ellipseLine(p(0, 68), 118 * s, 28 * s, Fade(active ? liquid : magic, active ? .53f : .19f));
    for (int i = 0; i < 8 && active; ++i) {
        const float angle = t * .45f + i * tau / 8;
        bar(p(std::cos(angle) * 107, 68 + std::sin(angle) * 23), 9 * s, 2 * s, angle * 57.3f, Fade(gold, .55f));
    }
    bar(p(0, 79), 180 * s, 13 * s, 0, {110, 71, 49, 255});
    for (float side : {-1.f, 1.f})
        bar(p(58 * side, 68), 19 * s, 32 * s, side * -11, {47, 46, 66, 255});
    if (pot.boom <= 0) {
        for (int i = -2; i < 3; ++i) {
            const float x = i * 18.f, flick = 17 + 5 * std::sin(t * 11 + i * 1.8f) + heat * 10;
            glow(p(x, 67), 72 * s, 65 * s, {254, 104, 37, 255}, .57f);
            triangle(p(x - 10, 73), p(x + 10, 73), p(x + std::sin(t * 8 + i) * 5, 73 - flick * 2), ORANGE);
            triangle(p(x - 5, 73), p(x + 5, 73), p(x, 73 - flick), gold);
        }
    }
    for (float side : {-1.f, 1.f}) {
        DrawRing(p(side * 96, -19), 11 * s, 18 * s, 0, 360, 30, {70, 74, 104, 255});
        DrawCircleLinesV(p(side * 96, -20), 16 * s, {115, 120, 151, 255});
    }
    ellipse(p(0, 0), 96 * s, 68 * s, {39, 43, 65, 255});
    ellipse(p(0, 7), 82 * s, 51 * s, {54, 60, 87, 255});
    ellipse(p(-42, 8), 7 * s, 31 * s, Fade({193, 206, 243, 255}, .20f));
    for (int i = 0; i < 5; ++i)
        DrawCircleV(p(-65 + i * 32.5f, 36 + std::sin(i * .78f) * 13), 2.9f * s, {107, 115, 145, 255});
    ellipse(p(0, -48), 87 * s, 22.5f * s, {28, 30, 47, 255});
    ellipse(p(0, -51), 81 * s, 18 * s, {100, 109, 143, 255});
    constexpr float surfaceWidth = 71, surfaceHeight = 14.5f;
    const auto surface = [&](float x, float y) { return p(x * surfaceWidth, -51 + y * surfaceHeight); };
    ellipse(surface(0, 0), surfaceWidth * s, surfaceHeight * s, mix(liquid, ink, .16f));
    // Keep each effect's center and its extent within the liquid ellipse.
    const float animatedTime = t * g_.motion();
    for (int i = 0; i < 3; ++i) {
        const float y = std::sin(animatedTime * 2.9f + i * 1.8f) * .32f;
        ellipse(surface((i - 1) * .20f, y), (31 - i * 4) * s, 2.4f * s,
                Fade(mix(liquid, WHITE, .48f), (active ? .20f : .11f) - i * .026f));
    }
    if (pot.splash > 0) {
        const float remaining = unit(pot.splash / .35f);
        const float alpha = remaining * remaining;
        const float radius = std::lerp(.90f, .23f, remaining);
        ellipseLine(surface(0, 0), radius * surfaceWidth * s, radius * surfaceHeight * s,
                    Fade(mix(pot.splashColor, WHITE, .45f), alpha));
    }
    if (heat > 0) {
        DrawRing(p(0, 4), 107 * s, 110 * s, -90, -90 + heat * 360, 48, Fade(gold, .90f));
    }
    if ((active || pot.splash > 0) && g_.motion() > 0) {
        const int bubbles = g_.save.settings.particles * (heat > 0 ? 4 : 2);
        for (int i = 0; i < bubbles; ++i) {
            const float phase = t * (1.65f + .19f * (i % 3)) + i * .618f;
            const float age = phase - std::floor(phase);
            const float x = .61f * std::sin(i * 2.4f + age * .42f);
            const float y = std::lerp(.32f, -.32f, age);
            const float opacity = std::sin(age * tau / 2) * (.26f + heat * .34f);
            const float radius = (1.4f + 1.4f * age + heat) * s;
            DrawCircleLinesV(surface(x, y), radius, Fade(mix(liquid, WHITE, .80f), opacity));
        }
    }
    if (pot.boom > 0)
        glow(p(0, -65), 390 * s, 235 * s, {255, 113, 65, 255}, std::pow(unit(pot.boom / .7f), 3.f));
}

void View::background(bool playing) {
    if (!playing && art_.menu.id) {
        const auto tex = art_.menu;
        const float scale = std::max(width / float(tex.width), height / float(tex.height)) * 1.028f;
        const float w = tex.width * scale, h = tex.height * scale;
        DrawTexturePro(tex, {0, 0, float(tex.width), float(tex.height)},
                       {(width - w) / 2 + std::sin(g_.clock * .26f) * 11, (height - h) / 2, w, h}, {}, 0, WHITE);
        DrawRectangle(0, 0, width, height, Fade(ink, g_.screen == Screen::Menu ? .15f : .56f));
        return;
    }
    DrawRectangleGradientV(0, 0, width, height, {49, 36, 73, 255}, {23, 18, 32, 255});
    for (int i = 0; i < 13; ++i)
        DrawLineEx({i * width / 12.f, 0}, {i * width / 12.f, height}, 3, Fade(ink, .28f));
    glow({174, 259}, 880, 962, {88, 156, 226, 255}, .40f);
    glow({1700, 255}, 910, 910, {242, 145, 83, 255}, .34f);
    glow({960, 235}, 540, 410, magic, .20f);
    for (int i = 0; i < 40; ++i) {
        const float x = std::fmod(i * 397.f + g_.clock * (3 + i % 4), float(width));
        const float y = std::fmod(i * 347.f, float(height)) + std::sin(g_.clock * .45f + i) * 14;
        DrawCircleV({x, y}, i % 3 ? 1.2f : 2, Fade(textColor, .21f + std::sin(g_.clock * 1.5f + i) * .14f));
    }
    if (!playing)
        return;
    DrawRectangleRounded({62, 105, 226, 292}, .81f, 18, {23, 22, 42, 255});
    DrawRectangleRounded({73, 117, 204, 268}, .83f, 18, {29, 47, 77, 255});
    DrawCircleV({215, 186}, 43, {245, 226, 174, 255});
    DrawCircleV({232, 172}, 39, {29, 47, 77, 255});
    for (int i = 0; i < 11; ++i)
        DrawCircleV({105.f + (i * 47) % 142, 142.f + (i * 51) % 202}, 1.4f, Fade(ice, .65f));
    DrawRectangle(171, 125, 8, 255, {73, 59, 72, 255});
    DrawRectangle(76, 250, 198, 8, {73, 59, 72, 255});
    DrawRectangleRounded({48, 384, 255, 17}, .55f, 12, {85, 58, 47, 255});
    DrawRectangle(1517, 308, 350, 14, {94, 64, 49, 255});
    for (int i = 0; i < 5; ++i) {
        const float x = 1556.f + i * 65.f;
        if (i % 2 == 0)
            bottle((i * 7 + 3) % static_cast<int>(potions.size()), {x, 282}, .66f, 1, true);
        else
            for (int j = 0; j < 3; ++j)
                bar({x + j * 11, 282 + j * 3.f}, 9, 46 - j * 5.f, j * 3.f - 3, mix({106, 68, 84, 255}, {85, 117, 105, 255}, j * .36f));
    }
    for (float x : {412.f, 1460.f}) {
        const float flick = std::sin(g_.clock * 9 + x);
        glow({x, 121}, 242, 219, {255, 164, 73, 255}, .43f + flick * .047f);
        DrawRectangleRounded({x - 7, 133, 14, 45}, .35f, 6, {212, 184, 139, 255});
        triangle({x - 6, 134}, {x + 6, 134}, {x + flick * 3, 110 + flick * 4}, gold);
        DrawCircleV({x, 127}, 4, {255, 229, 153, 255});
    }
    DrawCircleLinesV({960, 236}, 108, Fade(gold, .24f));
    DrawCircleLinesV({960, 236}, 84, Fade(gold, .19f));
    Vector2 marks[9];
    for (int i = 0; i < 9; ++i) {
        const float angle = i * tau / 8;
        const float r = i % 2 == 0 ? 75.f : 34.f;
        marks[i] = {960 + std::cos(angle) * r, 236 + std::sin(angle) * r};
    }
    DrawLineStrip(marks, 9, Fade(gold, .32f));
    DrawCircleV({960, 236}, 6, Fade(gold, .38f));
    DrawRectangle(0, 375, width, 4, Fade({165, 121, 115, 255}, .44f));
    DrawRectangleGradientV(0, 855, width, 225, {78, 48, 41, 255}, {36, 24, 28, 255});
    glow({866, 918}, 1750, 392, {161, 86, 62, 255}, .39f);
    DrawRectangle(0, 850, width, 9, {135, 89, 52, 255});
    DrawRectangle(0, 850, width, 2, Fade(gold, .39f));
    for (int i = 0; i < 6; ++i) {
        const float y = 865 + i * 36.f;
        DrawLineEx({0, y}, {width, y}, 2, Fade({139, 94, 61, 255}, .38f));
        for (int j = 0; j < 8; ++j) {
            const float x = static_cast<float>((i * 173 + j * 311) % width);
            DrawLineEx({x, y + 1}, {x, y + 35}, 2, Fade(ink, .38f));
        }
    }
}

void View::effects() const {
    for (const auto& e : g_.effects) {
        const float t = unit(e.life / e.total);
        const auto c = Fade(e.color, t);
        switch (e.kind) {
        case EffectKind::Ring: {
            const float radius = e.size + 134 * e.total * easeOut(1 - t);
            const Color edge = Fade(e.color, t * t * .82f);
            if (e.aspect == 1) {
                DrawRing(e.pos, radius, radius + 1.7f, 0, 360, 44, edge);
            } else {
                ellipseLine(e.pos, radius, radius * e.aspect, edge);
                ellipseLine(e.pos, radius + 3, radius * e.aspect + 2, Fade(e.color, t * t * .26f));
            }
            break;
        }
        case EffectKind::Smoke:
            glow(e.pos, (e.size + e.age * 29) * 2.6f, (e.size + e.age * 23) * 2.5f, e.color, .34f * t * (1 - .6f * t));
            break;
        case EffectKind::Star:
            star(e.pos, e.size, Fade(e.color, std::sin(t * tau / 2)), 70 * e.age * e.spin);
            break;
        case EffectKind::Snow:
            DrawCircleV(e.pos, e.size * .49f, c);
            break;
        case EffectKind::Coin:
            coin(e.pos, 9, .25f + .75f * std::abs(std::sin(e.age * 10 + e.spin)));
            break;
        case EffectKind::Heart:
            heart(e.pos, e.size, c);
            break;
        case EffectKind::Confetti:
            bar(e.pos, e.size * 1.55f, e.size * .68f, e.age * e.spin * 84, c);
            break;
        case EffectKind::Spark:
            DrawLineEx(e.pos, {e.pos.x - e.velocity.x * .033f, e.pos.y - e.velocity.y * .033f}, std::max(1.f, e.size * .6f), c);
            break;
        }
    }
    for (const auto& f : g_.floaters) {
        const float age = f.total - f.life;
        const float alpha = easeOut(age / .12f) * smooth(f.life / .4f);
        const float size = f.size * (1 - .24f * g_.motion() * (1 - easeOut(age / .21f)));
        label(f.text, f.position.x, f.position.y, size, Fade(f.color, alpha), Align::Center, true, true);
    }
}

void View::overlays() const {
    if (g_.bannerTime > 0 && !g_.admin) {
        const float appear = easeOut((g_.bannerTotal - g_.bannerTime) / .27f);
        const float alpha = unit(g_.bannerTime / .5f) * appear;
        DrawRectangle(0, 266, width, 120, Fade(ink, appear * alpha * .64f));
        label(g_.banner, 960, 325 - 21 * (1 - appear) * g_.motion(), 53 * (1 - .22f * (1 - appear) * g_.motion()), Fade(g_.bannerColor, alpha),
              Align::Center, true, true);
    }
    if (g_.messageTime > 0 && !g_.admin) {
        const float slide = (1 - easeOut(g_.messageAge / .19f)) * 13 * g_.motion();
        const float y = (g_.screen == Screen::Playing ? 704.f : 1028.f) + slide;
        const float alpha = smooth(g_.messageTime / .52f) * easeOut(g_.messageAge / .15f);
        const float messageSize = readableSize(21);
        const float w = std::clamp(MeasureTextEx(art_.bold, g_.message.c_str(), messageSize, messageSize * .025f).x + 60, 288.f, 1540.f);
        panel({960 - w / 2, y - 21, w, 42}, {31, 25, 47, 255}, {47, 39, 63, 255}, alpha * .94f, false);
        label(g_.message, 960, y, 21, Fade(textColor, alpha), Align::Center, true, false, w - 48);
    }
    if (g_.flash > 0 && !g_.save.settings.reducedMotion)
        DrawRectangle(0, 0, width, height, Fade(g_.flashColor, g_.flash * g_.flash * .56f));
    if (g_.fade > 0)
        DrawRectangle(0, 0, width, height, Fade(ink, std::pow(g_.fade, 1.5f)));
    if (g_.save.settings.showFPS)
        label(std::to_string(GetFPS()) + " FPS", 1890, 1047, 20, good, Align::Right, true, true);
}

void View::draw(float dt) {
    dt_ = dt;
    hits_.clear();
    keepHits_ = true;
    const auto current = g_.screen == Screen::Shop ? std::tuple{g_.screen, int(g_.shop), g_.shopPage, 0}
        : g_.screen == Screen::Book ? std::tuple{g_.screen, g_.bookTab, g_.bookPage, g_.bookFilter}
        : std::tuple{g_.screen, 0, 0, 0};
    if (current != content_) {
        contentAge_ = std::get<0>(content_) == g_.screen ? 0 : g_.age;
        content_ = current;
        lastHover_.reset();
    }
    contentAge_ = std::min(1.f, contentAge_ + dt);
    clickTime_ = std::max(0.f, clickTime_ - dt);
    const bool kitchen = g_.screen == Screen::Playing || g_.screen == Screen::Pause || g_.screen == Screen::GameOver;
    background(kitchen);
    switch (g_.screen) {
    case Screen::Menu: mainMenu(); break;
    case Screen::Setup: setup(); break;
    case Screen::Shop: shop(); break;
    case Screen::Book: book(); break;
    case Screen::Settings: settings(); break;
    case Screen::Help: help(); break;
    case Screen::Playing: play(); break;
    case Screen::Pause: play(); break;
    case Screen::GameOver: play(); break;
    }
    if (!kitchen)
        effects();
    overlays();
    if (g_.screen == Screen::Pause || (g_.screen == Screen::Playing && g_.pauseMix > .02f)) {
        keepHits_ = g_.screen == Screen::Pause;
        pause();
        keepHits_ = true;
    }
    if (g_.screen == Screen::GameOver)
        gameOver();
    if (g_.admin || g_.adminMix > .02f)
        admin();
    if (clickTime_ > 0 && clickScreen_ == g_.screen && clickAdmin_ == g_.admin &&
        g_.save.settings.particles > 0 && !g_.save.settings.reducedMotion) {
        const float left = clickTime_ / .24f;
        const float radius = 5 + 21 * easeOut(1 - left);
        DrawRing(clickAt_, radius, radius + 1.6f, 0, 360, 22, Fade(gold, .67f * left * left));
    }
}

} // namespace diner
