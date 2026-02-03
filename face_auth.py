try:
    import face_recognition
    HAS_FACE_RECOGNITION = True
except ImportError:
    HAS_FACE_RECOGNITION = False
    print("Warning: face_recognition not installed. Face matching will be simulated using OpenCV detection.")

import numpy as np
import cv2
import base64

# Load Haar Cascade for fallback face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

def get_face_encoding(image_data):
    """
    Decodes base64 image data and returns face encoding if found.
    """
    try:
        # Decode base64 string to image
        encoded_data = image_data.split(',')[1]
        nparr = np.frombuffer(base64.b64decode(encoded_data), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Convert to RGB (face_recognition uses RGB)
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        if HAS_FACE_RECOGNITION:
            # Detect faces and get encodings using the advanced library
            encodings = face_recognition.face_encodings(rgb_img)
            if len(encodings) > 0:
                return encodings[0]
        else:
            # Fallback: Detect if a face is present using OpenCV Haar Cascades
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            if len(faces) > 0:
                # Return a dummy encoding for the demo if face_recognition is missing
                return np.zeros(128) 
        return None
    except Exception as e:
        print(f"Error in get_face_encoding: {e}")
        return None

def compare_faces(known_encoding, face_image_data):
    """
    Compares a known encoding with a face from image data.
    """
    if HAS_FACE_RECOGNITION:
        new_encoding = get_face_encoding(face_image_data)
        if new_encoding is not None:
            matches = face_recognition.compare_faces([known_encoding], new_encoding, tolerance=0.5)
            return matches[0]
    else:
        # Fallback: If a face is detected in the image, count it as a match for the demo
        return get_face_encoding(face_image_data) is not None
    return False
