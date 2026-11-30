#include "media.hpp"
#include "embedded_assets.hpp"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <memory>
#include <numbers>

namespace diner {
namespace fs = std::filesystem;
namespace {

std::vector<unsigned char> fileBytes(const fs::path& file, std::uintmax_t limit = 64 * 1024 * 1024) {
    std::error_code error;
    const auto size = fs::file_size(file, error);
    if (error || size == 0 || size > limit)
        return {};
    std::ifstream stream(file, std::ios::binary);
    std::vector<unsigned char> bytes(static_cast<std::size_t>(size));
    return stream.read(reinterpret_cast<char*>(bytes.data()), bytes.size()) ? std::move(bytes) : std::vector<unsigned char>{};
}

std::vector<fs::path> imagesIn(const fs::path& folder) {
    std::error_code error;
    std::vector<fs::path> result;
    for (fs::directory_iterator iter(folder, error), end; !error && iter != end; iter.increment(error)) {
        if (!iter->is_regular_file(error))
            continue;
        auto ext = iter->path().extension().string();
        std::ranges::transform(ext, ext.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        if (ext == ".png" || ext == ".jpg" || ext == ".jpeg" || ext == ".webp")
            result.push_back(iter->path());
    }
    std::ranges::sort(result);
    return result;
}

std::string bossName(const fs::path& file) {
    auto utf8 = file.stem().u8string();
    std::string name(utf8.begin(), utf8.end());
    std::ranges::replace(name, '_', ' ');
    std::ranges::replace(name, '-', ' ');
    return name;
}

Font loadFont(std::span<const unsigned char> bytes) {
    if (bytes.empty())
        return GetFontDefault();
    std::vector<int> characters;
    for (int i = 32; i < 256; ++i)
        characters.push_back(i);
    for (int i = 0x400; i <= 0x45f; ++i)
        characters.push_back(i);
    for (int i : {0x2013, 0x2014, 0x2019, 0x2022, 0x2026, 0x2190, 0x2192, 0x221e, 0x25c6})
        characters.push_back(i);
    auto font = LoadFontFromMemory(".ttf", bytes.data(), static_cast<int>(bytes.size()), 56,
                                   characters.data(), static_cast<int>(characters.size()));
    if (font.texture.id)
        SetTextureFilter(font.texture, TEXTURE_FILTER_BILINEAR);
    return font.texture.id ? font : GetFontDefault();
}

enum class Waveform { Triangle, Sine, Square, Saw, Rumble, Noise };
struct Layer { double start, duration, from, to; Waveform wave; double gain, attack; };
struct SoundDef { double duration; std::vector<Layer> layers; };
const std::array<SoundDef, static_cast<std::size_t>(SoundCue::Count)> definitions{{
#include "sound_layers.inc"
}};

Sound synthesize(const SoundDef& def) {
    constexpr int sampleRate = 22050;
    std::vector<double> samples(static_cast<std::size_t>(def.duration * sampleRate), 0);
    std::mt19937 seed(11);
    std::uniform_real_distribution<double> noise(-1, 1);
    for (const auto& layer : def.layers) {
        const int first = static_cast<int>(layer.start * sampleRate);
        const int count = static_cast<int>(layer.duration * sampleRate);
        const double attack = std::max(1., layer.attack * sampleRate);
        double angle = 0, low = 0;
        for (int i = 0; i < count && first + i < static_cast<int>(samples.size()); ++i) {
            const double p = static_cast<double>(i) / count;
            angle += std::lerp(layer.from, layer.to, p) / sampleRate;
            const double phase = angle - std::floor(angle);
            double value;
            switch (layer.wave) {
            case Waveform::Triangle: value = 4 * std::abs(phase - .5) - 1; break;
            case Waveform::Sine: value = std::sin(phase * 2 * std::numbers::pi); break;
            case Waveform::Square: value = phase < .5 ? .6 : -.6; break;
            case Waveform::Saw: value = (phase * 2 - 1) * .7; break;
            default:
                const bool rumble = layer.wave == Waveform::Rumble;
                low += (noise(seed) - low) * (rumble ? .07 : .45);
                value = low * (rumble ? 3 : 1.6);
                break;
            }
            samples[first + i] += value * layer.gain * std::min(1., i / attack) * (1 - p) * (1 - p);
        }
    }
    double peak = .85;
    for (double sample : samples)
        peak = std::max(peak, std::abs(sample));
    std::vector<short> pcm;
    pcm.reserve(samples.size());
    for (double sample : samples)
        pcm.push_back(static_cast<short>(32767 * sample * .85 / peak));
    return LoadSoundFromWave({static_cast<unsigned>(pcm.size()), sampleRate, 16, 1, pcm.data()});
}

} // namespace

Texture2D Art::load(const fs::path& file) {
    const auto bytes = fileBytes(file);
    return loadImage(file.extension().string(), bytes);
}

Texture2D Art::loadAsset(const fs::path& folder, std::string_view path) {
    const auto texture = load(folder / path);
    return texture.id ? texture : loadEmbedded(path);
}

Texture2D Art::loadEmbedded(std::string_view path) {
    return loadImage(std::string(path.substr(path.find_last_of('.'))), embeddedBytes(path));
}

Texture2D Art::loadImage(std::string extension, std::span<const unsigned char> bytes) {
    if (bytes.empty())
        return {};
    std::ranges::transform(extension, extension.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    auto image = LoadImageFromMemory(extension.c_str(), bytes.data(), static_cast<int>(bytes.size()));
    if (!image.data)
        return {};
    const auto texture = LoadTextureFromImage(image);
    UnloadImage(image);
    if (texture.id) {
        SetTextureFilter(texture, TEXTURE_FILTER_BILINEAR);
        loaded_.push_back(texture);
    }
    return texture;
}

Texture2D Art::loadItem(const fs::path& folder, std::string_view kind, std::string_view id) {
    auto texture = loadAsset(folder, "items/" + std::string(kind) + "/" + std::string(id) + ".png");
    if (texture.id) {
        GenTextureMipmaps(&texture);
        SetTextureFilter(texture, TEXTURE_FILTER_TRILINEAR);
    }
    return texture;
}

Art::Art(const fs::path& root)
    : portraits(species.size()), ingredientIcons(ingredients.size()), bottles(potions.size()) {
    const auto folder = root / "assets";
    for (const auto& file : imagesIn(folder / "menu")) {
        menu = load(file);
        if (menu.id)
            break;
    }
    if (!menu.id) {
        for (const auto& asset : embeddedAssets()) {
            if (asset.path.starts_with("menu/") && (menu = loadEmbedded(asset.path)).id)
                break;
        }
    }
    if (!menu.id)
        menu = loadAsset(folder, "preview_v2/menus/main_tavern.png");
    for (const auto& file : imagesIn(folder / "boss")) {
        const auto texture = load(file);
        if (texture.id)
            bosses.push_back({bossName(file), texture});
    }
    if (bosses.empty()) {
        for (const auto& asset : embeddedAssets()) {
            if (!asset.path.starts_with("boss/"))
                continue;
            const auto texture = loadEmbedded(asset.path);
            if (texture.id) {
                const fs::path file(std::u8string(asset.path.begin(), asset.path.end()));
                bosses.push_back({bossName(file), texture});
            }
        }
    }
    // Linear filtering must not sample an opaque bottom row across the transparent top edge.
    for (const auto& boss : bosses)
        SetTextureWrap(boss.texture, TEXTURE_WRAP_CLAMP);
    for (std::size_t i = 0; i < species.size(); ++i) {
        if (!species[i].portrait.empty())
            portraits[i] = loadAsset(folder, "preview_v2/clients/" + std::string(species[i].portrait) + ".png");
    }
    for (std::size_t i = 0; i < ingredients.size(); ++i)
        ingredientIcons[i] = loadItem(folder, "ingredients", ingredients[i].id);
    for (std::size_t i = 0; i < potions.size(); ++i)
        bottles[i] = loadItem(folder, "potions", potions[i].id);
    emptyBottle = loadItem(folder, "potions", "empty");
    auto radial = GenImageGradientRadial(128, 128, 0, WHITE, BLANK);
    glow = LoadTextureFromImage(radial);
    UnloadImage(radial);
    loaded_.push_back(glow);

#if defined(__ANDROID__)
    font = loadFont(embeddedBytes("fonts/NotoSans-Regular.ttf"));
    bold = loadFont(embeddedBytes("fonts/NotoSans-Bold.ttf"));
#elif defined(_WIN32)
    wchar_t* buffer = nullptr;
    _wdupenv_s(&buffer, nullptr, L"WINDIR");
    const std::unique_ptr<wchar_t, decltype(&std::free)> windows(buffer, std::free);
    const auto fontRoot = windows ? fs::path(windows.get()) / "Fonts" : fs::path{};
    font = loadFont(fileBytes(fontRoot / "segoeui.ttf"));
    bold = loadFont(fileBytes(fontRoot / "segoeuib.ttf"));
#else
    const fs::path fontRoot = "/usr/share/fonts/truetype/dejavu";
    font = loadFont(fileBytes(fontRoot / "DejaVuSans.ttf"));
    bold = loadFont(fileBytes(fontRoot / "DejaVuSans-Bold.ttf"));
#endif
}

Art::~Art() {
    const auto defaultId = GetFontDefault().texture.id;
    if (font.texture.id != defaultId)
        UnloadFont(font);
    if (bold.texture.id != defaultId)
        UnloadFont(bold);
    for (auto texture : loaded_)
        UnloadTexture(texture);
}

Audio::Audio(const fs::path& root) {
    InitAudioDevice();
    ready_ = IsAudioDeviceReady();
    if (!ready_)
        return;
    last_.fill(-10);
    const std::array names{"menu.mp3", "game.mp3", "shop.mp3"};
    for (std::size_t i = 0; i < tracks_.size(); ++i) {
        auto& track = tracks_[i];
        track.bytes = fileBytes(root / "assets" / "music" / names[i]);
        if (track.bytes.empty())
            track.bytes = fileBytes(root / names[i]);
        const auto data = track.bytes.empty()
            ? embeddedBytes(std::string("music/") + names[i])
            : std::span<const unsigned char>(track.bytes);
        if (!data.empty()) {
            track.music = LoadMusicStreamFromMemory(".mp3", data.data(), static_cast<int>(data.size()));
            track.music.looping = true;
        }
    }
    for (std::size_t i = 0; i < sounds_.size(); ++i)
        sounds_[i] = synthesize(definitions[i]);
}

Audio::~Audio() {
    if (!ready_)
        return;
    for (const auto& track : tracks_) {
        if (track.music.frameCount)
            UnloadMusicStream(track.music);
    }
    for (auto sound : sounds_) {
        if (sound.frameCount)
            UnloadSound(sound);
    }
    CloseAudioDevice();
}

void Audio::frame(Game& game, float dt) {
    if (!ready_) {
        game.sounds.clear();
        return;
    }
    const bool inGame = game.screen == Screen::Playing || game.screen == Screen::Pause || game.screen == Screen::GameOver;
    const int desired = inGame ? 1 : game.screen == Screen::Shop ? 2 : 0;
    duck_ = toward(duck_, game.screen == Screen::Pause ? .4f : 1.f, 6, dt);
    for (int i = 0; i < static_cast<int>(tracks_.size()); ++i) {
        auto& track = tracks_[i];
        if (!track.music.frameCount)
            continue;
        const bool current = i == desired;
        if (current && !track.playing) {
            SetMusicVolume(track.music, 0);
            PlayMusicStream(track.music);
            track.playing = true;
        }
        if (!track.playing)
            continue;
        track.blend = toward(track.blend, current ? 1.f : 0.f, 6, dt);
        if (!current && track.blend < .002f) {
            StopMusicStream(track.music);
            track.blend = 0;
            track.playing = false;
        } else {
            SetMusicVolume(track.music, .55f * game.save.settings.music * duck_ * track.blend);
            UpdateMusicStream(track.music);
        }
    }
    for (const auto& cue : game.sounds) {
        const auto i = static_cast<std::size_t>(cue.sound);
        if (game.save.settings.sfx <= .01f || !sounds_[i].frameCount || game.clock - last_[i] < .035f)
            continue;
        last_[i] = game.clock;
        SetSoundVolume(sounds_[i], unit(cue.volume * game.save.settings.sfx));
        SetSoundPitch(sounds_[i], cue.pitch);
        PlaySound(sounds_[i]);
    }
    game.sounds.clear();
}

} // namespace diner
