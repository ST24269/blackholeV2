#!/usr/bin/env python3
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
