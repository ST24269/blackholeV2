#include <iostream>
#include <vector>
#include <cmath>
#include <random>
#include <algorithm>
#include <sstream>
#include <iomanip>
#include <SFML/Graphics.hpp>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

struct Vec3 {
    double x, y, z;
    Vec3(double x = 0, double y = 0, double z = 0) : x(x), y(y), z(z) {}
    Vec3 operator+(const Vec3& v) const { return Vec3(x + v.x, y + v.y, z + v.z); }
    Vec3 operator-(const Vec3& v) const { return Vec3(x - v.x, y - v.y, z - v.z); }
    Vec3 operator*(double t) const { return Vec3(x * t, y * t, z * t); }
    Vec3 operator/(double t) const { return Vec3(x / t, y / t, z / t); }
    double dot(const Vec3& v) const { return x * v.x + y * v.y + z * v.z; }
    double length() const { return sqrt(x * x + y * y + z * z); }
    Vec3 normalize() const { double l = length(); return l > 0 ? *this / l : Vec3(); }
};

class BlackHole {
public:
    Vec3 position;
    double mass;
    double schwarzschild_radius;
    
    BlackHole(Vec3 pos, double m) : position(pos), mass(m) {
        schwarzschild_radius = 2.0 * mass;
    }
    
    Vec3 gravitational_field(const Vec3& point) const {
        Vec3 r = point - position;
        double dist = r.length();
        if (dist < schwarzschild_radius * 1.1) return Vec3();
        double force_magnitude = mass / (dist * dist * dist);
        double relativistic_correction = 1.0 + 3.0 * schwarzschild_radius / (2.0 * dist);
        force_magnitude *= relativistic_correction;
        return r * (-force_magnitude);
    }
    
    bool hits_event_horizon(const Vec3& point) const {
        return (point - position).length() <= schwarzschild_radius;
    }
};

class LightRay {
public:
    Vec3 position, direction;
    std::vector<Vec3> path;
    bool escaped, absorbed;
    double energy;
    sf::Color color;
    
    LightRay(Vec3 pos, Vec3 dir, sf::Color c = sf::Color::Yellow) 
        : position(pos), direction(dir.normalize()), 
          escaped(false), absorbed(false), energy(1.0), color(c) {
        path.push_back(position);
    }
    
    void integrate_step(const BlackHole& bh, double dt) {
        if (absorbed || escaped) return;
        if (bh.hits_event_horizon(position)) {
            absorbed = true;
            color = sf::Color::Red;
            return;
        }
        if (position.length() > 50.0) {
            escaped = true;
            color = sf::Color::Green;
            return;
        }
        
        Vec3 k1_pos = direction;
        Vec3 k1_dir = bh.gravitational_field(position);
        Vec3 k2_pos = direction + k1_dir * (dt / 2.0);
        Vec3 k2_dir = bh.gravitational_field(position + k1_pos * (dt / 2.0));
        Vec3 k3_pos = direction + k2_dir * (dt / 2.0);
        Vec3 k3_dir = bh.gravitational_field(position + k2_pos * (dt / 2.0));
        Vec3 k4_pos = direction + k3_dir * dt;
        Vec3 k4_dir = bh.gravitational_field(position + k3_pos * dt);
        
        position = position + (k1_pos + k2_pos * 2.0 + k3_pos * 2.0 + k4_pos) * (dt / 6.0);
        direction = direction + (k1_dir + k2_dir * 2.0 + k3_dir * 2.0 + k4_dir) * (dt / 6.0);
        direction = direction.normalize();
        
        double dist = (position - bh.position).length();
        if (dist > bh.schwarzschild_radius) {
            energy *= (1.0 - bh.schwarzschild_radius / (2.0 * dist));
        }
        
        int red = std::min(255, (int)(255 * energy));
        int green = std::min(255, (int)(255 * energy * 0.8));
        int blue = std::min(255, (int)(255 * energy * 0.6));
        color = sf::Color(red, green, blue);
        path.push_back(position);
    }
};

class BlackHoleVisualization {
private:
    sf::RenderWindow window;
    BlackHole blackhole;
    std::vector<LightRay> light_rays;
    double zoom = 20.0;
    Vec3 camera_offset;
    bool simulation_running = false;
    bool simulation_paused = false;
    double time_step = 0.01;
    int simulation_speed = 1;
    
public:
    BlackHoleVisualization() : window(sf::VideoMode(1200, 800), "Black Hole Light Ray Simulation"),
                               blackhole(Vec3(0, 0, 0), 1.0) {
        window.setFramerateLimit(60);
    }
    
    Vec3 screen_to_world(sf::Vector2i screen_pos) {
        sf::Vector2f world_pos = window.mapPixelToCoords(screen_pos);
        return Vec3((world_pos.x - window.getSize().x/2) / zoom + camera_offset.x,
                   (world_pos.y - window.getSize().y/2) / zoom + camera_offset.y, 0);
    }
    
    sf::Vector2f world_to_screen(const Vec3& world_pos) {
        double screen_x = (world_pos.x - camera_offset.x) * zoom + window.getSize().x/2;
        double screen_y = (world_pos.y - camera_offset.y) * zoom + window.getSize().y/2;
        return sf::Vector2f(screen_x, screen_y);
    }
    
    void handle_input() {
        sf::Event event;
        while (window.pollEvent(event)) {
            if (event.type == sf::Event::Closed) window.close();
            if (event.type == sf::Event::KeyPressed) {
                if (event.key.code == sf::Keyboard::Space) {
                    if (simulation_running) simulation_paused = !simulation_paused;
                    else { simulation_running = true; simulation_paused = false; }
                }
                else if (event.key.code == sf::Keyboard::Num1) create_light_ring(8.0, 16);
                else if (event.key.code == sf::Keyboard::Num2) create_parallel_beam(15.0, 10, 5.0);
                else if (event.key.code == sf::Keyboard::C) light_rays.clear();
            }
            if (event.type == sf::Event::MouseButtonPressed && event.mouseButton.button == sf::Mouse::Left) {
                Vec3 start_pos = screen_to_world(sf::Vector2i(event.mouseButton.x, event.mouseButton.y));
                Vec3 direction = (Vec3(0, 0, 0) - start_pos).normalize();
                light_rays.emplace_back(start_pos, direction, sf::Color::Cyan);
            }
        }
    }
    
    void create_light_ring(double radius, int num_rays) {
        light_rays.clear();
        for (int i = 0; i < num_rays; ++i) {
            double theta = 2.0 * M_PI * i / num_rays;
            Vec3 start_pos(radius * cos(theta), radius * sin(theta), 0);
            Vec3 direction = (Vec3(0, 0, 0) - start_pos).normalize();
            light_rays.emplace_back(start_pos, direction, sf::Color::Yellow);
        }
    }
    
    void create_parallel_beam(double distance, int num_rays, double beam_width) {
        light_rays.clear();
        for (int i = 0; i < num_rays; ++i) {
            double y = (i - num_rays/2.0) * beam_width / num_rays;
            light_rays.emplace_back(Vec3(-distance, y, 0), Vec3(1, 0, 0), sf::Color::Yellow);
        }
    }
    
    void update_simulation() {
        if (!simulation_running || simulation_paused) return;
        bool any_active = false;
        for (auto& ray : light_rays) {
            if (!ray.absorbed && !ray.escaped) {
                ray.integrate_step(blackhole, time_step);
                any_active = true;
            }
        }
        if (!any_active) simulation_paused = true;
    }
    
    void render() {
        window.clear(sf::Color::Black);
        
        sf::CircleShape event_horizon(blackhole.schwarzschild_radius * zoom);
        event_horizon.setFillColor(sf::Color(50, 0, 0, 100));
        event_horizon.setOutlineColor(sf::Color::Red);
        event_horizon.setOutlineThickness(2);
        sf::Vector2f bh_screen = world_to_screen(blackhole.position);
        event_horizon.setOrigin(blackhole.schwarzschild_radius * zoom, blackhole.schwarzschild_radius * zoom);
        event_horizon.setPosition(bh_screen);
        window.draw(event_horizon);
        
        for (const auto& ray : light_rays) {
            if (ray.path.size() > 1) {
                for (size_t i = 1; i < ray.path.size(); ++i) {
                    sf::Vertex line[] = {
                        sf::Vertex(world_to_screen(ray.path[i-1]), ray.color),
                        sf::Vertex(world_to_screen(ray.path[i]), ray.color)
                    };
                    window.draw(line, 2, sf::Lines);
                }
            }
        }
        window.display();
    }
    
    void run() {
        std::cout << "Black Hole Simulation Started!\n";
        std::cout << "Controls: 1=Ring, 2=Beam, SPACE=Start, C=Clear, Click=Add Ray\n";
        while (window.isOpen()) {
            handle_input();
            update_simulation();
            render();
        }
    }
};

int main() {
    try {
        BlackHoleVisualization sim;
        sim.run();
    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }
    return 0;
}
