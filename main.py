"""
Black Hole Simulation - Self-Contained Build System
Generates, compiles, and runs C++ and Python visualizations
"""

import subprocess
import sys
import os
import platform
from pathlib import Path

# ============================================================================
# EMBEDDED SOURCE CODE
# ============================================================================

CPP_SOURCE = r"""#include <iostream>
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
"""

PYTHON_SOURCE = r"""#!/usr/bin/env python3
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

def schwarzschild_metric(r, M=1):
    return 1 - 2*M/r if r > 2*M else 0

def spacetime_curvature(X, Y, M=1):
    R = np.sqrt(X**2 + Y**2)
    R = np.maximum(R, 0.1)
    return -2*M / R**2

def gravitational_potential(X, Y, M=1):
    R = np.sqrt(X**2 + Y**2)
    R = np.maximum(R, 0.1)
    return -M / R

print("Creating visualizations...")
print("=" * 60)

# Common data
x = np.linspace(-10, 10, 50)
y = np.linspace(-10, 10, 50)
X, Y = np.meshgrid(x, y)

# Figure 1: Spacetime Curvature and Schwarzschild Metric
print("Figure 1: Spacetime Curvature")
fig1 = plt.figure(1, figsize=(12, 5))
fig1.canvas.manager.set_window_title('Figure 1: Spacetime Curvature')

ax1 = fig1.add_subplot(121, projection='3d')
ax2 = fig1.add_subplot(122)

Z = spacetime_curvature(X, Y)
ax1.plot_surface(X, Y, Z, cmap='viridis', alpha=0.8)
ax1.set_title('Spacetime Curvature (3D)')
ax1.set_xlabel('X')
ax1.set_ylabel('Y')
ax1.set_zlabel('Curvature')

r = np.linspace(2.1, 20, 100)
metric = [schwarzschild_metric(ri) for ri in r]
ax2.plot(r, metric, 'b-', linewidth=2)
ax2.axvline(x=2, color='r', linestyle='--', label='Event Horizon')
ax2.set_xlabel('Radius (r/M)')
ax2.set_ylabel('Metric Component g_tt')
ax2.set_title('Schwarzschild Metric')
ax2.grid(True)
ax2.legend()
fig1.tight_layout()

# Figure 2: Gravitational Potential and Light Deflection
print("Figure 2: Gravitational Potential")
fig2 = plt.figure(2, figsize=(12, 5))
fig2.canvas.manager.set_window_title('Figure 2: Gravitational Potential')

ax3 = fig2.add_subplot(121, projection='3d')
ax4 = fig2.add_subplot(122)

Z_potential = gravitational_potential(X, Y)
ax3.plot_surface(X, Y, Z_potential, cmap='plasma', alpha=0.8)
ax3.set_title('Gravitational Potential')
ax3.set_xlabel('X')
ax3.set_ylabel('Y')
ax3.set_zlabel('Potential')

b = np.linspace(2.5, 20, 100)
deflection = 4 / b
ax4.plot(b, deflection, 'r-', linewidth=2)
ax4.set_xlabel('Impact Parameter (b/M)')
ax4.set_ylabel('Deflection Angle (radians)')
ax4.set_title('Light Ray Deflection')
ax4.grid(True)
ax4.axvline(x=3*np.sqrt(3), color='orange', linestyle='--', label='Photon Sphere')
ax4.legend()
fig2.tight_layout()

# Figure 3: Effective Potential and Orbital Types
print("Figure 3: Orbital Dynamics")
fig3 = plt.figure(3, figsize=(12, 5))
fig3.canvas.manager.set_window_title('Figure 3: Orbital Dynamics')

ax5 = fig3.add_subplot(121)
ax6 = fig3.add_subplot(122, projection='3d')

r_orbit = np.linspace(2.1, 15, 200)
L_values = [3, 4, 5, 6]
for L in L_values:
    V_eff = -1/r_orbit + L**2/(2*r_orbit**2) - L**2/r_orbit**3
    ax5.plot(r_orbit, V_eff, label=f'L={L}')

ax5.set_xlabel('Radius (r/M)')
ax5.set_ylabel('Effective Potential')
ax5.set_title('Effective Potential for Different Angular Momenta')
ax5.axvline(x=2, color='r', linestyle='--', alpha=0.5, label='Event Horizon')
ax5.grid(True)
ax5.legend()
ax5.set_ylim([-0.5, 0.1])

theta = np.linspace(0, 4*np.pi, 200)
r_stable = 6 + 0.5*np.sin(3*theta)
x_orbit = r_stable * np.cos(theta)
y_orbit = r_stable * np.sin(theta)
z_orbit = 0.2 * np.sin(5*theta)

ax6.plot(x_orbit, y_orbit, z_orbit, 'b-', linewidth=2)
ax6.scatter([0], [0], [0], color='red', s=100, label='Black Hole')
ax6.set_title('Example Stable Orbit')
ax6.set_xlabel('X')
ax6.set_ylabel('Y')
ax6.set_zlabel('Z')
ax6.legend()
fig3.tight_layout()

print("=" * 60)
print("All 3 figures are now displayed!")
print("You should see 3 separate windows.")
print("Close all windows to exit.")
print("=" * 60)

# Show all figures at once
plt.show()
"""

# ============================================================================
# BUILD SYSTEM
# ============================================================================

class SimulationBuilder:
    def __init__(self):
        self.system = platform.system()
        self.cpp_file = "blackhole_simulation.cpp"
        self.python_file = "curvature_visualization.py"
        self.exe_name = "blackhole_sim.exe" if self.system == "Windows" else "blackhole_sim"
        
    def create_source_files(self):
        """Generate source files from embedded code"""
        print("=" * 60)
        print("CREATING SOURCE FILES")
        print("=" * 60)
        
        # Create C++ file
        with open(self.cpp_file, 'w') as f:
            f.write(CPP_SOURCE)
        print(f"✓ Created {self.cpp_file}")
        
        # Create Python file
        with open(self.python_file, 'w') as f:
            f.write(PYTHON_SOURCE)
        print(f"✓ Created {self.python_file}")
        
        return True
    
    def detect_compiler(self):
        """Detect available C++ compiler"""
        compilers = ['g++', 'clang++', 'cl']
        for compiler in compilers:
            try:
                result = subprocess.run([compiler, '--version'], 
                                      capture_output=True, timeout=5)
                if result.returncode == 0:
                    return compiler
            except (FileNotFoundError, subprocess.TimeoutExpired):
                continue
        return None
    
    def check_sfml(self):
        """Check if SFML is available"""
        test_code = '#include <SFML/Graphics.hpp>\nint main() { return 0; }'
        test_file = 'sfml_test.cpp'
        
        try:
            with open(test_file, 'w') as f:
                f.write(test_code)
            
            compiler = self.detect_compiler()
            if not compiler:
                return False
            
            if self.system == "Windows" and compiler == "cl":
                cmd = [compiler, '/EHsc', test_file]
            else:
                cmd = [compiler, test_file, '-lsfml-graphics', 
                       '-lsfml-window', '-lsfml-system']
            
            result = subprocess.run(cmd, capture_output=True, timeout=10)
            
            # Cleanup
            for f in ['sfml_test.cpp', 'sfml_test', 'sfml_test.exe', 'sfml_test.obj']:
                if Path(f).exists():
                    Path(f).unlink()
            
            return result.returncode == 0
        except Exception:
            return False
    
    def compile_cpp(self):
        """Compile the C++ simulation"""
        print("\n" + "=" * 60)
        print("COMPILING C++ SIMULATION")
        print("=" * 60)
        
        if not Path(self.cpp_file).exists():
            print(f"⚠ {self.cpp_file} not found, creating it...")
            self.create_source_files()
        
        compiler = self.detect_compiler()
        if not compiler:
            print("❌ No C++ compiler found!")
            print("Please install: g++ (MinGW/GCC), clang++, or MSVC")
            return False
        
        if not self.check_sfml():
            print("❌ SFML library not found!")
            print("Install SFML: https://www.sfml-dev.org/download.php")
            return False
        
        if self.system == "Windows" and compiler == "cl":
            cmd = [compiler, '/EHsc', '/std:c++17', self.cpp_file, 
                   '/Fe:' + self.exe_name]
        else:
            cmd = [compiler, '-std=c++17', '-O2', self.cpp_file, 
                   '-o', self.exe_name, '-lsfml-graphics', 
                   '-lsfml-window', '-lsfml-system']
        
        print(f"Compiling with: {compiler}")
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print(f"✓ Successfully compiled: {self.exe_name}")
                return True
            else:
                print("❌ Compilation failed!")
                print("\nErrors:", result.stderr)
                return False
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def run_cpp_simulation(self):
        """Run the compiled C++ simulation"""
        print("\n" + "=" * 60)
        print("RUNNING C++ SIMULATION")
        print("=" * 60)
        
        if not Path(self.exe_name).exists():
            print(f"❌ {self.exe_name} not found. Compiling...")
            if not self.compile_cpp():
                return False
        
        print(f"Starting {self.exe_name}...\n")
        
        try:
            exe_path = f"./{self.exe_name}" if self.system != "Windows" else self.exe_name
            subprocess.run([exe_path])
            return True
        except KeyboardInterrupt:
            print("\n✓ Stopped by user")
            return True
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def run_python_visualization(self):
        """Run the Python visualization"""
        print("\n" + "=" * 60)
        print("RUNNING PYTHON VISUALIZATION")
        print("=" * 60)
        
        if not Path(self.python_file).exists():
            print(f"⚠ {self.python_file} not found, creating it...")
            self.create_source_files()
        
        try:
            # Check if matplotlib and numpy are installed
            try:
                import matplotlib
                import numpy
            except ImportError as e:
                print(f"❌ Missing required packages: {e}")
                print("Install with: pip install matplotlib numpy")
                return False
            
            print("Starting visualization...")
            print("All 3 figures will be displayed. Close all windows to continue.\n")
            subprocess.run([sys.executable, self.python_file])
            return True
        except KeyboardInterrupt:
            print("\n✓ Stopped by user")
            return True
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def run_both_parallel(self):
        """Run C++ and Python visualizations in parallel"""
        print("\n" + "=" * 60)
        print("RUNNING BOTH SIMULATIONS IN PARALLEL")
        print("=" * 60)
        
        import threading
        
        def run_cpp():
            if Path(self.exe_name).exists():
                try:
                    exe_path = f"./{self.exe_name}" if self.system != "Windows" else self.exe_name
                    subprocess.run([exe_path])
                except Exception as e:
                    print(f"C++ Error: {e}")
        
        def run_python():
            if Path(self.python_file).exists():
                try:
                    subprocess.run([sys.executable, self.python_file])
                except Exception as e:
                    print(f"Python Error: {e}")
        
        # Create threads
        cpp_thread = threading.Thread(target=run_cpp, daemon=True)
        python_thread = threading.Thread(target=run_python, daemon=True)
        
        print("Starting C++ simulation...")
        cpp_thread.start()
        
        import time
        time.sleep(1)  # Small delay to let C++ window open first
        
        print("Starting Python visualization...")
        python_thread.start()
        
        # Wait for both to complete
        cpp_thread.join()
        python_thread.join()
        
        print("\n✓ Both simulations completed")
        return True
    def interactive_menu(self):    
        """Interactive menu"""
        while True:
            print("\n" + "=" * 60)
            print("BLACK HOLE SIMULATION")
            print("=" * 60)
            print("1. Create source files")
            print("2. Compile C++ simulation")
            print("3. Run C++ simulation")
            print("4. Run Python visualization")
            print("5. Build and run everything")
            print("6. Clean build files")
            print("0. Exit")
            print("=" * 60)
            
            choice = input("\nChoice: ").strip()
            
            if choice == "1":
                self.create_source_files()
            elif choice == "2":
                self.compile_cpp()
            elif choice == "3":
                self.run_cpp_simulation()
            elif choice == "4":
                self.run_python_visualization()
            elif choice == "5":
                self.create_source_files()
                if self.compile_cpp():
                    self.run_cpp_simulation()
                self.run_python_visualization()
            elif choice == "6":
                self.clean()
            elif choice == "0":
                break
    
    def clean(self):
        """Clean build files"""
        files = [self.cpp_file, self.python_file, self.exe_name, 
                 '*.o', '*.obj']
        for pattern in files:
            if '*' in pattern:
                for f in Path('.').glob(pattern):
                    f.unlink()
                    print(f"✓ Removed {f}")
            else:
                f = Path(pattern)
                if f.exists():
                    f.unlink()
                    print(f"✓ Removed {f}")


def main():
    builder = SimulationBuilder()
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1].lower()
        if cmd == "create":
            builder.create_source_files()
        elif cmd == "compile":
            builder.compile_cpp()
        elif cmd == "cpp":
            builder.run_cpp_simulation()
        elif cmd == "python":
            builder.run_python_visualization()
        elif cmd == "all":
            builder.create_source_files()
            if builder.compile_cpp():
                builder.run_cpp_simulation()
            builder.run_python_visualization()
        elif cmd == "parallel":
            builder.create_source_files()
            if builder.compile_cpp():
                builder.run_both_parallel()
            else:
                builder.run_python_visualization()
        elif cmd == "clean":
            builder.clean()
        else:
            print("Usage: python main.py [create|compile|cpp|python|all|parallel|clean]")
    else:
        builder.interactive_menu()


if __name__ == "__main__":
    main()