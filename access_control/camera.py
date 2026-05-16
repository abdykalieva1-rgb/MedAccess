import cv2
from .models import AccessLog

class VideoCamera:
    def __init__(self):
        self.video = cv2.VideoCapture(0)
        self.current_status = {
            'is_allowed': False, 'temp': 36.6,
            'cap': True, 'gown': True, 'gloves': True
        }

    def __del__(self):
        self.video.release()

    def get_frame(self):
        success, image = self.video.read()
        if not success: return None
        ret, jpeg = cv2.imencode('.jpg', image)
        return jpeg.tobytes()