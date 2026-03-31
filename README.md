# Eye Disease Prediction System using Deep Learning (Flask + CNN)

## Overview
This is a web-based eye disease prediction system that uses a Convolutional Neural Network (CNN) model to classify retinal images.  
The system is built using Flask for the backend and TensorFlow/Keras for deep learning.

Users can upload eye images and receive predicted disease results with confidence scores.

---

## Features

- User and Admin authentication system
- Image upload for prediction
- Deep learning-based disease classification
- Real-time prediction with confidence score
- User prediction history tracking
- Admin panel to manage users and view all predictions
- SQLite database integration

---

## Diseases Detected

- Cataract  
- Glaucoma  
- Diabetic Retinopathy  
- Normal Eye (depending on dataset/classes)

---

## Tech Stack

Frontend:
- HTML
- CSS
- Jinja Templates
- JavaScript

Backend:
- Flask (Python)

Machine Learning:
- TensorFlow / Keras
- CNN (Convolutional Neural Network)

Database:
- SQLite

---

## Project Structure

eye-disease-project/
│
├── app.py
├── train.py
├── database/
├── static/
├── templates/
│   ├── auth/
│   ├── admin/
│   └── user/
├── model/
├── README.md

---

## Installation and Setup

### 1. Clone the repository
```bash
git clone https://github.com/BinaBasnet/eye-disease-project.git
cd eye-disease-project