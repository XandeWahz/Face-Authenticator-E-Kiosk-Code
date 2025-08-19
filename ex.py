import streamlit as st
import cv2
import face_recognition
import threading
import numpy as np
import os

# Define the Camera class
class Camera:
    def __init__(self, camera_index=1, width=1280, height=720):
        self.cap = cv2.VideoCapture(camera_index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        if not self.cap.isOpened():
            st.error("Failed to open the camera. Please check if it's connected.")
        
        self.frame = None
        self.thread = threading.Thread(target=self._capture_frames)
        self.thread.daemon = True
        self.thread.start()

    def _capture_frames(self):
        while self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                self.frame = frame
            else:
                st.error("Failed to capture frame. Check the camera connection.")
                break

    def stop(self):
        self.cap.release()
        self.thread.join()

# Load known users' images and encode them
def load_known_users(image_paths_with_names):
    known_encodings = []
    known_names = []
    
    for name, image_path in image_paths_with_names:
        if not os.path.exists(image_path):
            st.error(f"Image not found for {name} at {image_path}. Please check the path.")
            continue
        
        user_image = face_recognition.load_image_file(image_path)
        user_image_encoding = face_recognition.face_encodings(user_image)
        
        if len(user_image_encoding) > 0:
            known_encodings.append(user_image_encoding[0])
            known_names.append(name)
        else:
            st.error(f"No face found in {name}'s image.")
    
    return known_encodings, known_names

# Function for face recognition
def recognize_faces(frame, known_encodings, known_names, model='hog', resize_factor=0.75, num_jitters=1, tolerance=0.55):
    small_frame = cv2.resize(frame, (0, 0), fx=resize_factor, fy=resize_factor)
    rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
    
    face_locations = face_recognition.face_locations(rgb_small_frame, model=model)
    face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations, num_jitters=num_jitters)
    
    for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
        matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=tolerance)
        name = "Unknown"

        if True in matches:
            match_index = matches.index(True)
            name = known_names[match_index]
            return name  # Return name if authenticated

    return None  # No recognized face found

# Known users' paths
image_paths_with_names = [
    ("Xander", r"C:\Users\Xande\Downloads\xanderfaceid2.jpg"),
    ("Royden", r"C:\Users\Xande\Downloads\royden.png"),
    ("Ashil", r"C:\Users\Xande\Downloads\Ashil.jpg"),
    ("Yu Xin", r"C:\Users\Xande\Downloads\Yuxin.jpg"),
    ("Derek",r"C:\Users\Xande\Downloads\derek'.jpg"),
    ("Pei Pei",r"C:\Users\Xande\Downloads\PeiPei.jpg")
]
known_encodings, known_names = load_known_users(image_paths_with_names)

# Streamlit UI setup
st.title("Hotpot - Face Authentication")

# Initialize session state variables
if 'authenticated_user' not in st.session_state:
    st.session_state['authenticated_user'] = None
if 'last_orders' not in st.session_state:
    st.session_state['last_orders'] = {}
if 'order_placed' not in st.session_state:
    st.session_state['order_placed'] = False
if 'show_menu' not in st.session_state:
    st.session_state['show_menu'] = False
if 'reset_cart' not in st.session_state:
    st.session_state['reset_cart'] = False
if 'reorder_flag' not in st.session_state:
    st.session_state['reorder_flag'] = False  # Flag to handle reordering last items

# Camera object
camera = None

# Guest option to skip face authentication
if st.session_state['authenticated_user'] is None:
    if st.button("Order as Guest"):
        st.session_state['authenticated_user'] = "Guest"
        st.session_state['show_menu'] = True

# Start face authentication button
if st.session_state['authenticated_user'] is None and not st.session_state['order_placed']:
    if st.button("Start Face Authentication"):
        if camera is None:
            camera = Camera()
        frame_window = st.image([])

        # Start face recognition process
        if known_encodings:
            while camera.cap.isOpened() and st.session_state['authenticated_user'] is None:
                if camera.frame is not None:
                    recognized_name = recognize_faces(camera.frame, known_encodings, known_names)
                    
                    if recognized_name:
                        st.session_state['authenticated_user'] = recognized_name
                        st.success(f"Welcome, {recognized_name}!")
                        camera.stop()
                        st.session_state['show_menu'] = True
                        break
                    else:
                        frame_rgb = cv2.cvtColor(camera.frame, cv2.COLOR_BGR2RGB)
                        frame_window.image(frame_rgb, channels="RGB")
    else:
        st.warning("Click 'Start Face Authentication' to begin.")

elif st.session_state['order_placed']:
    # Show "Reorder" and "Back to Start Page" buttons after order is placed
    st.success("Thank you for your order!")
    if st.button("Back to Start Page"):
        st.session_state['authenticated_user'] = None
        st.session_state['order_placed'] = False
        st.session_state['show_menu'] = False
    st.write("---")

else:
    # If user is authenticated, show button to access menu if not already in the menu
    authenticated_user = st.session_state['authenticated_user']
    st.write(f"Hello {authenticated_user}, please proceed to place your order.")
    
    if not st.session_state['show_menu']:
        if st.button("Go to Menu"):
            st.session_state['show_menu'] = True

# Menu and ordering system
if st.session_state['show_menu']:
    st.header("Menu")
    menu = {
        "Signature Hotpot (Beef/Chicken)": 30,
        "Mala Hotpot": 32,
        "Tomato Hotpot": 32,
        "Sichuan Hotpot": 34,
    }

    # Reset cart quantities if needed
    if st.session_state['reset_cart']:
        for item in menu.keys():
            st.session_state[item] = 0
        st.session_state['reset_cart'] = False  # Disable cart reset after quantities are reset

    # Populate cart with last order if reorder button was clicked
    if st.session_state['reorder_flag'] and st.session_state['authenticated_user'] in st.session_state['last_orders']:
        last_order = st.session_state['last_orders'][st.session_state['authenticated_user']]
        for item, quantity in last_order.items():
            st.session_state[item] = quantity  # Set each item in the session state
        st.session_state['reorder_flag'] = False  # Reset the reorder flag after loading

    # Display reorder button if previous order exists for this user
    if st.session_state['authenticated_user'] in st.session_state['last_orders']:
        if st.button("Reorder Last Item"):
            st.session_state['reorder_flag'] = True  # Set the flag to trigger reloading last order

    # Collect order
    order = {}
    for item, price in menu.items():
        quantity = st.number_input(f"{item} (${price})", min_value=0, max_value=10, step=1, key=item)
        if quantity > 0:
            order[item] = quantity

    # Calculate total price
    total_price = sum(menu[item] * quantity for item, quantity in order.items())

    # Order summary
    st.write("### Bill")
    if order:
        for item, quantity in order.items():
            st.write(f"{item} x{quantity}: ${menu[item] * quantity:.2f}")
        st.write(f"**Total: ${total_price:.2f}**")
    else:
        st.write("No items selected.")

    # Confirmation button
    if st.button("Place Order"):
        if order:
            # Save the current order as the last order for the user
            st.session_state['last_orders'][st.session_state['authenticated_user']] = order
            st.session_state['order_placed'] = True
            st.session_state['reset_cart'] = True  # Enable cart reset for the next order
            st.success("Your order has been placed successfully!")
        else:
            st.warning("Please select at least one item to place an order.")

    # Display the reorder button at the bottom of the menu
    st.write("---")
    if st.session_state['order_placed'] and st.button("Reorder"):
        st.session_state['order_placed'] = False
        st.session_state['show_menu'] = True
    
    # Add "Back to Start Page" button at the bottom of the page
    if st.button("Back to Start Page"):
        st.session_state['authenticated_user'] = None
        st.session_state['order_placed'] = False
        st.session_state['show_menu'] = False

