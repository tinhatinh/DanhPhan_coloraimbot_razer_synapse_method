import sys
import os
import time
import ctypes
import numpy as np
import win32api
import cv2

# Thêm thư mục logic để import
sys.path.append(os.path.join(os.path.dirname(__file__), 'logic'))
from rzctl import RZCONTROL
from capture import capture

# Cấu hình
CONFIG = {
    'fov': 50,                    # Kích thước vùng kiểm tra (pixel)
    'smoothing': 3,               # Smooth factor (cao hơn = mượt hơn)
    'speed': 1.5,                 # Tốc độ di chuyển (tăng lên)
    'offset_y': -6,               # Offset Y (dương = xuống, âm = lên) - aim xuống body
    'offset_x': 0,                # Offset X
    'sensitivity': 1.0,           # Độ nhạy
    'aimbot_hotkeys': [0x11, 0x01],  # 0x11 = Ctrl, 0x01 = Left Mouse
    'min_contour_area': 50,       # Minimum area để filter noise
    'lock_duration': 3.0,        # Lock target trong 3 giây
    # HSV color bounds (purple)
    'lower_hsv': [150, 76, 123],  # H, S, V lower
    'upper_hsv': [160, 197, 255], # H, S, V upper
    'show_debug': False,          # Hiển thị cửa sổ debug
    'lock_target': True           # Lock target khi phát hiện
}

# Hotkeys
VK_F1 = 112  # Reload config
VK_F2 = 113  # Exit

class DanhPhanColorAimbot:
    def __init__(self):
        # Import config watcher để lấy kích thước màn hình
        from logic.config_watcher import cfg
        
        self.rz = RZCONTROL(os.path.join(os.path.dirname(__file__), 'logic', 'rzctl.dll'))
        self.screen_width, self.screen_height = self.get_screen_resolution()
        
        # Lock target variables
        self.locked_target = None
        self.lock_start_time = 0
        
        # HSV color bounds
        self.lower_color = np.array(CONFIG['lower_hsv'])
        self.upper_color = np.array(CONFIG['upper_hsv'])
        self.kernel = np.ones((3, 3), np.uint8)
        
        # Khởi tạo Razer driver
        if not self.rz.init():
            print("Cannot initialize Razer driver!")
            print("Make sure Razer Synapse is running")
            sys.exit(1)
        
        print("Razer driver initialized successfully!")
        print("Using capture module!")
        print("Color aimbot with HSV detection ready!")
        
    def get_screen_resolution(self):
        """Lấy độ phân giải màn hình"""
        user32 = ctypes.windll.user32
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    
    def capture_screen(self, region=None):
        """Capture màn hình dùng capture từ sunone"""
        frame = capture.get_new_frame()
        return frame
    
    def detect_color_hsv(self, frame):
        """Phát hiện màu trong frame dùng HSV color space"""
        # Convert sang HSV
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Create mask với HSV bounds
        mask = cv2.inRange(hsv, self.lower_color, self.upper_color)
        
        # Dilate để làm nổi bật vùng
        dilated = cv2.dilate(mask, self.kernel, iterations=5)
        
        # Threshold
        thresh = cv2.threshold(dilated, 60, 255, cv2.THRESH_BINARY)[1]
        
        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        return contours
    
    def find_target(self, frame):
        """Tìm mục tiêu dựa trên màu dùng contours"""
        # Frame từ sunone capture đã là detection window (45x45)
        if frame is None:
            return None, None
        
        h, w = frame.shape[:2]
        screen_center = (w // 2, h // 2)
        
        # Detect contours với HSV
        contours = self.detect_color_hsv(frame)
        
        if not contours:
            # Vẽ debug khi không có target
            if CONFIG['show_debug']:
                debug_frame = frame.copy()
                cv2.line(debug_frame, (w//2 - 10, h//2), (w//2 + 10, h//2), (255, 255, 0), 1)
                cv2.line(debug_frame, (w//2, h//2 - 10), (w//2, h//2 + 10), (255, 255, 0), 1)
                cv2.rectangle(debug_frame, (0, 0), (w-1, h-1), (255, 0, 0), 2)
                # Hiển thị trạng thái lock
                if self.locked_target is not None:
                    status = "LOCKED (Tracking)"
                    color = (0, 255, 255)
                else:
                    status = "No Target"
                    color = (0, 0, 255)
                cv2.putText(debug_frame, status, (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
                cv2.imshow('Color Detection', debug_frame)
            return None, frame
        
        # Tìm contour gần center nhất với minimum area filter
        min_distance = float('inf')
        closest_center = None

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < CONFIG['min_contour_area']:
                continue  # Bỏ qua contour quá nhỏ (noise)

            moments = cv2.moments(contour)
            if moments['m00'] != 0:
                center = (int(moments['m10'] / moments['m00']), int(moments['m01'] / moments['m00']))
                distance = np.sqrt((center[0] - screen_center[0]) ** 2 + (center[1] - screen_center[1]) ** 2)

                if distance < min_distance:
                    min_distance = distance
                    closest_center = center
        
        if closest_center is None:
            if CONFIG['show_debug']:
                debug_frame = frame.copy()
                cv2.line(debug_frame, (w//2 - 10, h//2), (w//2 + 10, h//2), (255, 255, 0), 1)
                cv2.line(debug_frame, (w//2, h//2 - 10), (w//2, h//2 + 10), (255, 255, 0), 1)
                cv2.rectangle(debug_frame, (0, 0), (w-1, h-1), (255, 0, 0), 2)
                status = "No Target"
                cv2.putText(debug_frame, status, (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                cv2.imshow('Color Detection', debug_frame)
            return None, frame
        
        local_mean_x, local_mean_y = closest_center
        
        # Convert sang screen coordinates (center của detection window)
        screen_center_x = self.screen_width // 2
        screen_center_y = self.screen_height // 2
        
        # Offset từ center của detection window
        offset_x = local_mean_x - w // 2
        offset_y = local_mean_y - h // 2
        
        # Screen coordinates
        screen_x = screen_center_x + offset_x
        screen_y = screen_center_y + offset_y
        
        # Vẽ debug
        if CONFIG['show_debug']:
            debug_frame = frame.copy()
            # Vẽ contours
            cv2.drawContours(debug_frame, contours, -1, (0, 255, 0), 1)
            # Vẽ center của closest contour
            cv2.circle(debug_frame, (int(local_mean_x), int(local_mean_y)), 5, (0, 0, 255), -1)
            # Vẽ điểm aim thực tế (có offset)
            aim_x = local_mean_x + CONFIG['offset_x']
            aim_y = local_mean_y + CONFIG['offset_y']
            cv2.circle(debug_frame, (int(aim_x), int(aim_y)), 3, (255, 0, 255), -1)
            # Vẽ line từ detected point đến aim point
            cv2.line(debug_frame, (int(local_mean_x), int(local_mean_y)), (int(aim_x), int(aim_y)), (255, 0, 255), 1)
            # Vẽ center crosshair
            cv2.line(debug_frame, (w//2 - 10, h//2), (w//2 + 10, h//2), (255, 255, 0), 1)
            cv2.line(debug_frame, (w//2, h//2 - 10), (w//2, h//2 + 10), (255, 255, 0), 1)
            # Vẽ FOV box
            cv2.rectangle(debug_frame, (0, 0), (w-1, h-1), (255, 0, 0), 2)
            # Hiển thị trạng thái lock
            status = "LOCKED" if self.locked_target is not None else "Target Found"
            color = (0, 255, 255) if self.locked_target is not None else (0, 255, 0)
            cv2.putText(debug_frame, status, (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
            cv2.putText(debug_frame, f"Offset: {CONFIG['offset_y']}", (5, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
            cv2.imshow('Color Detection', debug_frame)
        
        return int(screen_x), int(screen_y)
    
    def aim(self, target_x, target_y):
        """Di chuyển chuột đến mục tiêu"""
        center_x = self.screen_width // 2
        center_y = self.screen_height // 2
        
        # Tính offset
        offset_x = target_x - center_x + CONFIG['offset_x']
        offset_y = target_y - center_y + CONFIG['offset_y']
        
        # Apply smoothing và speed
        smoothing = max(CONFIG['smoothing'], 1)
        speed = CONFIG['speed'] * max(0.1, CONFIG['sensitivity'])
        
        move_x = offset_x / smoothing * speed
        move_y = offset_y / smoothing * speed
        
        # Di chuyển chuột bằng Razer
        self.rz.mouse_move(int(move_x), int(move_y), True)
    
    def reload_config(self):
        """Hiển thị config hiện tại"""
        print("\n" + "="*50)
        print("CONFIG CURRENT:")
        print("="*50)
        print(f"  HSV Lower: {CONFIG['lower_hsv']}")
        print(f"  HSV Upper: {CONFIG['upper_hsv']}")
        print(f"  FOV: {CONFIG['fov']}")
        print(f"  Smoothing: {CONFIG['smoothing']}")
        print(f"  Speed: {CONFIG['speed']}")
        print(f"  Offset Y: {CONFIG['offset_y']} (âm = lên đầu, dương = xuống)")
        print(f"  Offset X: {CONFIG['offset_x']}")
        print(f"  Min Contour Area: {CONFIG['min_contour_area']}")
        print(f"  Lock Duration: {CONFIG['lock_duration']}s")
        print(f"  Lock Target: {CONFIG['lock_target']}")
        print("="*50 + "\n")
    
    def run(self):
        """Main loop"""
        print("\n" + "="*50)
        print("DanhPhan Color Aimbot - Razer Synapse Method")
        print("="*50)
        hotkey_names = []
        for hk in CONFIG['aimbot_hotkeys']:
            if hk == 0x01:
                hotkey_names.append("Left Mouse")
            elif hk == 0x02:
                hotkey_names.append("Right Mouse")
            elif hk == 0x11:
                hotkey_names.append("Ctrl")
        print(f"  Hotkey aimbot: {' + '.join(hotkey_names)}")
        print(f"  HSV Lower: {CONFIG['lower_hsv']}")
        print(f"  HSV Upper: {CONFIG['upper_hsv']}")
        print(f"  FOV: {CONFIG['fov']}")
        print(f"  Smoothing: {CONFIG['smoothing']}")
        print(f"  Speed: {CONFIG['speed']}")
        print(f"  Offset Y: {CONFIG['offset_y']} (lên đầu)")
        print(f"  Min Contour Area: {CONFIG['min_contour_area']}")
        print(f"  Lock Duration: {CONFIG['lock_duration']}s")
        print(f"  Lock Target: {'Bật' if CONFIG['lock_target'] else 'Tắt'}")
        print(f"  Debug window: {'Bật' if CONFIG['show_debug'] else 'Tắt'}")
        print(f"  Detection window: 45x45")
        print(f"  F1: Reload config")
        print(f"  F2: Exit")
        print("="*50 + "\n")
        
        try:
            while True:
                # F1 - Reload config
                if win32api.GetAsyncKeyState(VK_F1) & 32768:
                    self.reload_config()
                    time.sleep(0.3)
                
                # F2 - Exit
                if win32api.GetAsyncKeyState(VK_F2) & 32768:
                    print("Exiting...")
                    break
                
                # Capture screen cho debug
                frame = self.capture_screen()
                
                # Debug window - luôn hiển thị
                if CONFIG['show_debug'] and frame is not None:
                    self.find_target(frame)
                
                # Aimbot hotkey - check cả 2 nút
                hotkey_pressed = any(win32api.GetAsyncKeyState(hk) & 32768 for hk in CONFIG['aimbot_hotkeys'])
                if hotkey_pressed:
                    if frame is not None:
                        # Find target
                        target_x, target_y = self.find_target(frame)

                        if target_x is not None and target_y is not None:
                            # Lock target nếu bật
                            if CONFIG['lock_target']:
                                # Nếu chưa có lock, hoặc target mới gần hơn 10 pixel, thì update
                                if self.locked_target is None:
                                    self.locked_target = (target_x, target_y)
                                    self.lock_start_time = time.time()
                                else:
                                    # Tính khoảng cách giữa target mới và locked target
                                    locked_dx = target_x - self.locked_target[0]
                                    locked_dy = target_y - self.locked_target[1]
                                    locked_dist = np.sqrt(locked_dx**2 + locked_dy**2)
                                    # Chỉ update nếu target mới khác biệt đáng kể (>10 pixel)
                                    if locked_dist > 10:
                                        self.locked_target = (target_x, target_y)
                                        self.lock_start_time = time.time()

                            # Aim to target
                            self.aim(target_x, target_y)
                        elif CONFIG['lock_target'] and self.locked_target is not None:
                            # Nếu có target đã lock, tiếp tục aim vào nó
                            lock_duration = time.time() - self.lock_start_time
                            if lock_duration < CONFIG['lock_duration']:  # Lock theo config
                                self.aim(self.locked_target[0], self.locked_target[1])
                            else:
                                self.locked_target = None  # Hết thời gian lock
                else:
                    # Nhả phím, reset lock
                    self.locked_target = None
                
                # Sleep nhỏ để giảm CPU
                time.sleep(0.001)
                
        except KeyboardInterrupt:
            print("Stopped")
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    aimbot = DanhPhanColorAimbot()
    aimbot.run()
