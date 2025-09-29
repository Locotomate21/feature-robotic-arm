import cv2
import mediapipe as mp
import math
import tkinter as tk
from PIL import Image, ImageTk
import numpy as np
import time

# ==============================
# Configuración MediaPipe
# ==============================
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

# ==============================
# Funciones auxiliares
# ==============================
def ensure_object_attributes(obj):
    """Asegura que el objeto tenga todos los atributos necesarios"""
    if not hasattr(obj, 'has_been_moved'):
        obj.has_been_moved = False
    if not hasattr(obj, 'is_placed'):
        obj.is_placed = False
    if not hasattr(obj, 'placement_zone'):
        obj.placement_zone = None
    if not hasattr(obj, 'original_x'):
        obj.original_x = obj.x
    if not hasattr(obj, 'original_y'):
        obj.original_y = obj.y
    return obj

# ==============================
# Clase del Brazo Robótico
# ==============================
class RoboticArm:
    def __init__(self, base_x, base_y):
        self.base_x = base_x
        self.base_y = base_y
        
        self.link1_length = 150
        self.link2_length = 120
        self.link3_length = 80
        
        self.base_angle = 0
        self.shoulder_angle = 45
        self.elbow_angle = -30
        self.wrist_angle = 0
        
        self.gripper_open = True
        self.gripper_width = 20
        self.holding_object = None
        
        self.angle_limits = {
            'base': (-180, 180),
            'shoulder': (-90, 90),
            'elbow': (-135, 135),
            'wrist': (-90, 90)
        }
        
        self.move_speed = 1.5
        self.smooth_factor = 0.15
        self.target_angles = {
            'base': 0,
            'shoulder': 45,
            'elbow': -30,
            'wrist': 0
        }

    def calculate_positions(self):
        positions = {}
        positions['base'] = (self.base_x, self.base_y)
        
        base_rad = math.radians(self.base_angle)
        shoulder_rad = math.radians(self.shoulder_angle)
        elbow_rad = math.radians(self.elbow_angle)
        wrist_rad = math.radians(self.wrist_angle)
        
        shoulder_x = self.base_x + self.link1_length * math.cos(base_rad + shoulder_rad)
        shoulder_y = self.base_y + self.link1_length * math.sin(base_rad + shoulder_rad)
        positions['shoulder'] = (shoulder_x, shoulder_y)
        
        elbow_x = shoulder_x + self.link2_length * math.cos(base_rad + shoulder_rad + elbow_rad)
        elbow_y = shoulder_y + self.link2_length * math.sin(base_rad + shoulder_rad + elbow_rad)
        positions['elbow'] = (elbow_x, elbow_y)
        
        end_x = elbow_x + self.link3_length * math.cos(base_rad + shoulder_rad + elbow_rad + wrist_rad)
        end_y = elbow_y + self.link3_length * math.sin(base_rad + shoulder_rad + elbow_rad + wrist_rad)
        positions['end_effector'] = (end_x, end_y)
        
        return positions

    def move_to_target(self, target_x, target_y):
        dx = target_x - self.base_x
        dy = target_y - self.base_y
        
        self.target_angles['base'] = math.degrees(math.atan2(dy, dx))
        distance = math.sqrt(dx*dx + dy*dy)
        
        max_reach = self.link1_length + self.link2_length + self.link3_length
        if distance > max_reach:
            distance = max_reach
        
        if distance > 0:
            cos_elbow = (self.link1_length**2 + self.link2_length**2 - distance**2) / (2 * self.link1_length * self.link2_length)
            cos_elbow = max(-1, min(1, cos_elbow))
            
            self.target_angles['elbow'] = math.degrees(math.acos(cos_elbow)) - 180
            self.target_angles['shoulder'] = math.degrees(math.atan2(target_y - self.base_y, target_x - self.base_x)) - self.target_angles['elbow']/2

    def update_movement(self):
        for joint in ['base', 'shoulder', 'elbow', 'wrist']:
            current_angle = getattr(self, f'{joint}_angle')
            target_angle = self.target_angles[joint]
            diff = target_angle - current_angle
            
            if abs(diff) > 0.5:
                new_angle = current_angle + (diff * self.smooth_factor)
                min_angle, max_angle = self.angle_limits[joint]
                new_angle = max(min_angle, min(max_angle, new_angle))
                setattr(self, f'{joint}_angle', new_angle)
            else:
                setattr(self, f'{joint}_angle', target_angle)

    def control_gripper(self, open_gripper):
        if open_gripper and not self.gripper_open:
            self.gripper_open = True
            self.gripper_width = 20
        elif not open_gripper and self.gripper_open:
            self.gripper_open = False
            self.gripper_width = 5

    def draw(self, canvas):
        positions = self.calculate_positions()
        
        canvas.create_oval(self.base_x - 25, self.base_y - 25, 
                          self.base_x + 25, self.base_y + 25,
                          fill="gray", outline="black", width=3)
        canvas.create_text(self.base_x, self.base_y, text="🏭", font=("Arial", 20))
        
        canvas.create_line(positions['base'][0], positions['base'][1],
                          positions['shoulder'][0], positions['shoulder'][1],
                          fill="red", width=8)
        
        canvas.create_line(positions['shoulder'][0], positions['shoulder'][1],
                          positions['elbow'][0], positions['elbow'][1],
                          fill="blue", width=6)
        
        canvas.create_line(positions['elbow'][0], positions['elbow'][1],
                          positions['end_effector'][0], positions['end_effector'][1],
                          fill="green", width=4)
        
        joints = ['shoulder', 'elbow', 'end_effector']
        colors = ['orange', 'purple', 'cyan']
        sizes = [15, 12, 10]
        
        for joint, color, size in zip(joints, colors, sizes):
            x, y = positions[joint]
            canvas.create_oval(x - size//2, y - size//2, x + size//2, y + size//2,
                              fill=color, outline="black", width=2)
        
        end_x, end_y = positions['end_effector']
        gripper_angle = math.radians(self.base_angle + self.shoulder_angle + self.elbow_angle + self.wrist_angle)
        
        finger_length = 15
        finger1_x = end_x + finger_length * math.cos(gripper_angle + math.pi/4)
        finger1_y = end_y + finger_length * math.sin(gripper_angle + math.pi/4)
        finger2_x = end_x + finger_length * math.cos(gripper_angle - math.pi/4)
        finger2_y = end_y + finger_length * math.sin(gripper_angle - math.pi/4)
        
        if self.gripper_open:
            canvas.create_line(end_x, end_y, finger1_x, finger1_y, fill="gold", width=4)
            canvas.create_line(end_x, end_y, finger2_x, finger2_y, fill="gold", width=4)
        else:
            canvas.create_line(end_x, end_y, end_x + 10, end_y, fill="gold", width=6)
        
        return positions['end_effector']

# ==============================
# Sistema de detección de gestos
# ==============================
def detect_robot_gesture(landmarks, w, h):
    if not landmarks:
        return None, None, None

    thumb_tip = landmarks[4]
    index_tip = landmarks[8]
    middle_tip = landmarks[12]
    ring_tip = landmarks[16]
    pinky_tip = landmarks[20]

    hand_center_x = int((thumb_tip.x + index_tip.x + middle_tip.x) * w / 3)
    hand_center_y = int((thumb_tip.y + index_tip.y + middle_tip.y) * h / 3)

    d_thumb_index = math.hypot((thumb_tip.x - index_tip.x) * w, (thumb_tip.y - index_tip.y) * h)
    gripper_open = d_thumb_index > 30
    
    fingers_spread = 0
    center_x = sum([landmarks[i].x for i in [4, 8, 12, 16, 20]]) / 5
    center_y = sum([landmarks[i].y for i in [4, 8, 12, 16, 20]]) / 5
    
    for tip in [thumb_tip, index_tip, middle_tip, ring_tip, pinky_tip]:
        distance_from_center = math.hypot((tip.x - center_x) * w, (tip.y - center_y) * h)
        if distance_from_center > 20:
            fingers_spread += 1
    
    move_speed = max(1, fingers_spread)
    
    return (hand_center_x, hand_center_y), gripper_open, move_speed

# ==============================
# Objetos para manipular
# ==============================
class ManipulationObject:
    def __init__(self, x, y, obj_type, name):
        self.x = x
        self.y = y
        self.original_x = x
        self.original_y = y
        self.type = obj_type
        self.name = name
        self.color = self.get_color_by_type()
        self.size = 25
        self.being_held = False
        self.has_been_moved = False
        self.is_placed = False
        self.placement_zone = None

    def get_color_by_type(self):
        colors = {'box': 'brown', 'cylinder': 'silver', 'sphere': 'gold'}
        return colors.get(self.type, 'gray')

    def draw(self, canvas):
        if self.is_placed:
            outline_color = "darkgreen"
            fill_color = self.color
            text_color = "white"
        elif self.has_been_moved:
            outline_color = "orange"
            fill_color = self.color
            text_color = "yellow"
        else:
            outline_color = "black"
            fill_color = self.color
            text_color = "white"

        if self.type == 'box':
            canvas.create_rectangle(self.x - self.size, self.y - self.size,
                                  self.x + self.size, self.y + self.size,
                                  fill=fill_color, outline=outline_color, width=2)
            canvas.create_text(self.x, self.y, text="📦", font=("Arial", 16))
        elif self.type == 'cylinder':
            canvas.create_oval(self.x - self.size, self.y - self.size//2,
                             self.x + self.size, self.y + self.size//2,
                             fill=fill_color, outline=outline_color, width=2)
            canvas.create_text(self.x, self.y, text="🥫", font=("Arial", 16))
        elif self.type == 'sphere':
            canvas.create_oval(self.x - self.size, self.y - self.size,
                             self.x + self.size, self.y + self.size,
                             fill=fill_color, outline=outline_color, width=2)
            canvas.create_text(self.x, self.y, text="⚽", font=("Arial", 16))

        if self.is_placed:
            status_text = f"{self.name} ✅"
        elif self.has_been_moved:
            status_text = f"{self.name} (REINTENTABLE)"
        else:
            status_text = self.name
        
        canvas.create_text(self.x, self.y - self.size - 10, text=status_text,
                         fill=text_color, font=("Arial", 8))

        if self.is_placed:
            canvas.create_text(self.x, self.y + self.size + 15, text="✅",
                             font=("Arial", 12))
        elif self.has_been_moved:
            canvas.create_text(self.x, self.y + self.size + 15, text="🔄",
                             font=("Arial", 12))

# ==============================
# Configuración de la ventana
# ==============================
root = tk.Tk()
root.title("🦾 Simulador de Brazo Robótico Industrial AR")
root.geometry("1000x700")

canvas_width, canvas_height = 800, 600
canvas = tk.Canvas(root, width=canvas_width, height=canvas_height, bg="darkslategray")
canvas.pack(pady=10)

control_frame = tk.Frame(root)
control_frame.pack(fill=tk.X, padx=10)

status_label = tk.Label(control_frame, text="🤖 Robot: Listo | 🎯 Objetivo: Ninguno | 🤏 Pinza: Abierta",
                       font=("Arial", 10))
status_label.pack(pady=5)

info_label = tk.Label(control_frame, 
                     text="Controles: ✋ Mano abierta = Mover rápido | 🤏 Dedos juntos = Cerrar pinza | 👋 Mueve la mano para dirigir el brazo",
                     wraplength=800, justify=tk.LEFT, font=("Arial", 9))
info_label.pack()

# ==============================
# Inicialización
# ==============================
robot_arm = RoboticArm(400, 300)

objects = [
    ManipulationObject(500, 400, 'box', 'Caja A'),
    ManipulationObject(550, 400, 'cylinder', 'Cilindro B'),
    ManipulationObject(450, 400, 'sphere', 'Esfera C'),
    ManipulationObject(480, 350, 'box', 'Caja D'),
    ManipulationObject(520, 350, 'cylinder', 'Cilindro E'),
]

for obj in objects:
    ensure_object_attributes(obj)

assembly_zones = [
    {'x': 650, 'y': 200, 'width': 100, 'height': 60, 'name': 'Zona A', 'objects': [], 'target_count': 2},
    {'x': 650, 'y': 280, 'width': 100, 'height': 60, 'name': 'Zona B', 'objects': [], 'target_count': 2},
    {'x': 650, 'y': 360, 'width': 100, 'height': 60, 'name': 'Zona C', 'objects': [], 'target_count': 1},
]

total_objects_placed = 0

# ==============================
# Loop principal
# ==============================
with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.5) as hands:

    def loop():
        global total_objects_placed
        
        ret, frame = cap.read()
        if not ret:
            root.after(15, loop)
            return

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        results = hands.process(rgb_frame)
        target_pos = None
        gripper_open = True
        move_speed = 1

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            target_pos, gripper_open, move_speed = detect_robot_gesture(hand.landmark, w, h)
            mp_drawing.draw_landmarks(frame, hand, mp.solutions.hands.HAND_CONNECTIONS)
            
            if target_pos:
                cv2.circle(frame, target_pos, 15, (0, 255, 0), 3)
                cv2.putText(frame, "TARGET", (target_pos[0] - 30, target_pos[1] - 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        canvas.delete("all")

        small_frame = cv2.resize(frame, (200, 150))
        img = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)))
        canvas.imgtk = img
        canvas.create_image(canvas_width - 210, 10, anchor="nw", image=img)
        canvas.create_text(canvas_width - 110, 170, text="🎥 Control Manual", fill="white")

        # Dibujar zonas
        for zone in assembly_zones:
            objects_in_zone = len(zone['objects'])
            progress = objects_in_zone / zone['target_count'] if zone['target_count'] > 0 else 0
            
            if progress >= 1.0:
                zone_color = "lightgreen"
                border_color = "darkgreen"
            elif progress > 0:
                zone_color = "lightyellow"
                border_color = "orange"
            else:
                zone_color = "lightblue"
                border_color = "navy"
            
            canvas.create_rectangle(zone['x'], zone['y'], 
                                  zone['x'] + zone['width'], zone['y'] + zone['height'],
                                  fill=zone_color, outline=border_color, width=3)
            
            canvas.create_text(zone['x'] + zone['width']//2, zone['y'] + 15,
                             text=zone['name'], fill=border_color, font=("Arial", 10, "bold"))
            
            counter_text = f"{objects_in_zone}/{zone['target_count']}"
            canvas.create_text(zone['x'] + zone['width']//2, zone['y'] + 35,
                             text=counter_text, fill=border_color, font=("Arial", 12, "bold"))
            
            bar_width = zone['width'] - 20
            bar_x = zone['x'] + 10
            bar_y = zone['y'] + zone['height'] - 15
            
            canvas.create_rectangle(bar_x, bar_y, bar_x + bar_width, bar_y + 8,
                                  fill="white", outline="gray")
            
            progress_width = int(bar_width * progress)
            if progress_width > 0:
                progress_color = "green" if progress >= 1.0 else "orange"
                canvas.create_rectangle(bar_x, bar_y, bar_x + progress_width, bar_y + 8,
                                      fill=progress_color, outline="")
            
            for j, obj in enumerate(zone['objects']):
                obj.x = zone['x'] + 20 + (j * 30)
                obj.y = zone['y'] + zone['height'] // 2
                obj.draw(canvas)

        max_reach = robot_arm.link1_length + robot_arm.link2_length + robot_arm.link3_length
        canvas.create_oval(robot_arm.base_x - max_reach, robot_arm.base_y - max_reach,
                          robot_arm.base_x + max_reach, robot_arm.base_y + max_reach,
                          outline="white", width=1, dash=(5, 5))
        
        if target_pos:
            canvas_x = int((target_pos[0] / w) * canvas_width)
            canvas_y = int((target_pos[1] / h) * canvas_height)
            robot_arm.move_to_target(canvas_x, canvas_y)
            robot_arm.move_speed = move_speed

        robot_arm.update_movement()
        robot_arm.control_gripper(gripper_open)
        end_effector_pos = robot_arm.draw(canvas)

        available_objects = 0
        for obj in objects:
            ensure_object_attributes(obj)
            
            if not obj.is_placed:
                obj.draw(canvas)
                available_objects += 1
                
                distance_to_arm = math.hypot(obj.x - end_effector_pos[0], obj.y - end_effector_pos[1])
                if distance_to_arm < 80:
                    canvas.create_oval(obj.x - 35, obj.y - 35, obj.x + 35, obj.y + 35,
                                     outline="lime", width=2)
                    canvas.create_text(obj.x, obj.y + 50, text="EN ALCANCE", 
                                     fill="lime", font=("Arial", 8, "bold"))
                elif distance_to_arm < 150:
                    canvas.create_oval(obj.x - 35, obj.y - 35, obj.x + 35, obj.y + 35,
                                     outline="yellow", width=2)
                    canvas.create_text(obj.x, obj.y + 50, text="ACÉRCATE", 
                                     fill="yellow", font=("Arial", 8))

        # Agarrar objeto
        if not robot_arm.gripper_open and robot_arm.holding_object is None:
            for obj in objects:
                ensure_object_attributes(obj)
                
                distance = math.hypot(obj.x - end_effector_pos[0], obj.y - end_effector_pos[1])
                if distance < 80:
                    if obj.is_placed:
                        for zone in assembly_zones:
                            if obj in zone['objects']:
                                zone['objects'].remove(obj)
                                total_objects_placed -= 1
                        obj.is_placed = False
                        obj.placement_zone = None
                    
                    robot_arm.holding_object = obj
                    obj.being_held = True
                    print(f"🤖 Agarrando: {obj.name}")
                    break

        # Soltar objeto
        elif robot_arm.gripper_open and robot_arm.holding_object:
            held_obj = robot_arm.holding_object
            ensure_object_attributes(held_obj)
            held_obj.x, held_obj.y = end_effector_pos
            held_obj.being_held = False
            placed_in_zone = False

            for zone in assembly_zones:
                if (zone['x'] <= held_obj.x <= zone['x'] + zone['width'] and
                    zone['y'] <= held_obj.y <= zone['y'] + zone['height']):
                    
                    if held_obj not in zone['objects']:
                        zone['objects'].append(held_obj)
                        held_obj.is_placed = True
                        held_obj.placement_zone = zone['name']
                        total_objects_placed += 1
                        placed_in_zone = True
                        held_obj.x = zone['x'] + zone['width'] // 2
                        held_obj.y = zone['y'] + zone['height'] // 2
                        print(f"✅ {held_obj.name} → {zone['name']} | Total: {total_objects_placed}/5")
                        break
            
            if not placed_in_zone:
                held_obj.is_placed = False
                held_obj.placement_zone = None
            
            robot_arm.holding_object = None

        if robot_arm.holding_object:
            robot_arm.holding_object.x, robot_arm.holding_object.y = end_effector_pos

        # Panel de estadísticas
        canvas.create_rectangle(10, 10, 320, 180, fill="black", outline="cyan", width=2)
        canvas.create_text(15, 25, anchor="w", text="🦾 SISTEMA ROBÓTICO INDUSTRIAL", 
                         fill="cyan", font=("Arial", 10, "bold"))
        
        canvas.create_text(15, 45, anchor="w", text=f"Base: {robot_arm.base_angle:.1f}°", fill="white")
        canvas.create_text(15, 60, anchor="w", text=f"Hombro: {robot_arm.shoulder_angle:.1f}°", fill="white")
        canvas.create_text(15, 75, anchor="w", text=f"Codo: {robot_arm.elbow_angle:.1f}°", fill="white")
        canvas.create_text(15, 90, anchor="w", text=f"Muñeca: {robot_arm.wrist_angle:.1f}°", fill="white")
        
        canvas.create_text(15, 105, anchor="w", 
                         text=f"Pinza: {'🟢 ABIERTA' if robot_arm.gripper_open else '🔴 CERRADA'}", 
                         fill="lightgreen" if robot_arm.gripper_open else "red")
        
        total_in_zones = sum(len(zone['objects']) for zone in assembly_zones)
        canvas.create_text(15, 125, anchor="w", 
                         text=f"📊 Global: {total_objects_placed}/5 | En zonas: {total_in_zones} | Libres: {available_objects}", 
                         fill="yellow", font=("Arial", 9, "bold"))
        
        canvas.create_text(15, 145, anchor="w", 
                         text=f"🔍 Pinza: {'CERRADA' if not robot_arm.gripper_open else 'ABIERTA'} | Progreso: {int(total_in_zones/5*100)}%", 
                         fill="cyan", font=("Arial", 8))
        
        canvas.create_text(15, 165, anchor="w", 
                         text=f"Zonas: A({len(assembly_zones[0]['objects'])}) B({len(assembly_zones[1]['objects'])}) C({len(assembly_zones[2]['objects'])})", 
                         fill="lightgreen", font=("Arial", 8))

        # Progreso general
        total_target = sum(zone['target_count'] for zone in assembly_zones)
        overall_progress = total_in_zones / total_target if total_target > 0 else 0
        
        canvas.create_rectangle(10, canvas_height - 80, 300, canvas_height - 10, 
                              fill="darkblue", outline="white", width=2)
        canvas.create_text(15, canvas_height - 65, anchor="w", text="📋 PROGRESO DE ENSAMBLAJE:", 
                         fill="white", font=("Arial", 10, "bold"))
        
        bar_width = 250
        bar_height = 20
        bar_x = 15
        bar_y = canvas_height - 45
        
        canvas.create_rectangle(bar_x, bar_y, bar_x + bar_width, bar_y + bar_height,
                              fill="gray", outline="white")
        
        progress_width = int(bar_width * overall_progress)
        if progress_width > 0:
            color = "lime" if overall_progress >= 1.0 else "orange"
            canvas.create_rectangle(bar_x, bar_y, bar_x + progress_width, bar_y + bar_height,
                                  fill=color, outline="")
        
        progress_text = f"{int(overall_progress * 100)}% COMPLETADO ({total_in_zones}/{total_target})"
        if overall_progress >= 1.0:
            progress_text = "🎉 ¡ENSAMBLAJE COMPLETADO! 🎉"
            
        canvas.create_text(bar_x + bar_width // 2, bar_y + bar_height // 2,
                         text=progress_text, fill="white", font=("Arial", 9, "bold"))

        status_parts = []
        status_parts.append(f"🤖 Robot: {'Moviendo' if target_pos else 'Parado'}")
        status_parts.append(f"🎯 Objetivo: {f'({int(end_effector_pos[0])}, {int(end_effector_pos[1])})' if target_pos else 'Ninguno'}")
        status_parts.append(f"🤏 Pinza: {'Abierta' if robot_arm.gripper_open else 'Cerrada'}")
        
        if robot_arm.holding_object:
            status_parts.append(f"📦 Sosteniendo: {robot_arm.holding_object.name}")
        
        status_label.config(text=" | ".join(status_parts))

        root.after(15, loop)

    loop()
    root.mainloop()

cap.release()
cv2.destroyAllWindows()