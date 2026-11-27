#pragma once

#include "media.hpp"

#include <map>
#include <string_view>
#include <tuple>

namespace diner {

enum class Action {
    None, Menu, Setup, Start, Resume, Shop, Book, Settings, Help, Quit,
    Mode, Difficulty, ShopTab, ShopPage, Buy, BookTab, BookPage, Filter,
    Pause, Brew, Clear, Skill, Ingredient, Tray, Music, Sfx, Shake, Particles,
    Hints, Fps, VSync, Motion, Display, TestSound, ResetSettings, ResetProgress, Admin
};

struct Hit {
    Rectangle rect;
    Action action;
    int index = 0;
};

struct Canvas {
    Vector2 offset;
    float scale;
    Vector2 design(Vector2 point) const;
};

Canvas fitCanvas(int screenWidth, int screenHeight);

class View {
public:
    View(Game& game, Art& art);
    void draw(float dt);
    std::optional<Hit> hit(Vector2 position) const;
    void pointerMoved(Vector2 oldPosition);
    void click(Vector2 position);

    int slider = -1;
    float confirm = 0;
    bool pressed = false;

private:
    enum class Align { Center, Left, Right };

    Game& g_;
    Art& art_;
    std::vector<Hit> hits_;
    struct Control { float hover = 0, press = 0, active = 0; };
    std::map<std::tuple<Screen, Action, int>, Control> controls_;
    std::map<Action, float> values_;
    std::tuple<Screen, int, int, int> content_{Screen::Menu, 0, 0, 0};
    std::optional<Hit> lastHover_;
    Vector2 clickAt_{};
    Screen clickScreen_ = Screen::Menu;
    bool clickAdmin_ = false;
    float clickTime_ = 0;
    float contentAge_ = 0;
    bool keepHits_ = true;
    float dt_ = 0;

    void label(std::string_view text, float x, float y, float size, Color color = textColor,
               Align align = Align::Center, bool bold = false, bool shadow = false, float maxWidth = 0) const;
    void panel(Rectangle r, Color fill = panelColor, Color border = {87, 71, 111, 255},
               float alpha = 1, bool shadow = true) const;
    void button(Rectangle rect, std::string_view title, Action action, int index = 0, bool enabled = true,
                bool active = false, std::string_view detail = {}, Color color = panelColor, float size = 24,
                float impulse = 0, float opacity = 1);
    Control animate(Action action, int index, Rectangle rect, bool enabled, bool active = false, float impulse = 0);
    float animateValue(Action action, float value);
    Rectangle enter(Rectangle rect, int order) const;
    void registerHit(Rectangle rect, Action action, int index = 0);
    void imageFit(Texture2D texture, Vector2 at, float w, float h, Color tint = WHITE, float rotation = 0) const;
    void glow(Vector2 at, float w, float h, Color color, float opacity) const;
    void ingredient(int index, Vector2 at, float scale, Color background = panelColor, float opacity = 1) const;
    void bottle(int index, Vector2 at, float scale, float opacity = 1, bool lit = false) const;
    void movingBottle(int index, Vector2 at, float scale, float opacity, float angle) const;
    void portrait(int index, Vector2 at, float size, float phase, float opacity, int bossArt = -1) const;
    void coin(Vector2 at, float radius, float scale = 1) const;
    void heart(Vector2 at, float radius, Color color) const;
    void hourglass(Vector2 at, float scale, Color color, float fill) const;
    void shield(Vector2 at, float scale, Color color) const;
    void cauldron(Vector2 at, float scale, const Cauldron& pot, float time) const;
    void background(bool playing);
    void effects() const;
    void overlays() const;
    void mainMenu();
    void setup();
    void play();
    void clientCard(const Client& client, float exit = 0);
    void pause();
    void gameOver();
    void shop();
    void book();
    void settings();
    void help();
    void admin();
    void back(std::string_view heading);
    void page(int page, int total, Action action);
};

} // namespace diner
