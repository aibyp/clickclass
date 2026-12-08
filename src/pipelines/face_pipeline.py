import dlib 
import numpy as np
import face_recognition_models
from sklearn.svm import SVC
import streamlit as st

from src.database.db import get_all_students


@st.cache_resource
def load_dlib_models():
    detector=dlib.get_frontal_face_detector()

    sp=dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
                            )

    facerec=dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
        )

    return detector, sp, facerec


def get_face_embeddings(image_np):
    detector,sp,facerec =load_dlib_models()
    faces=detector(image_np, 1)

    encodings =[]

    for face in faces:
        shape=sp(image_np, face)
        face_descriptor=facerec.compute_face_descriptor(image_np,shape,1) #128 embeddings 

        encodings.append(np.array(face_descriptor))
    return encodings



@st.cache_resource   #as this is heavy , we dont want it to rerun 
def get_trained_model():
    X=[]
    y=[]

    student_db=get_all_students()

    if not student_db:
        return None

    for student in student_db:
        embedding=student.get('face_embedding')
        if embedding:
            X.append(np.array(embedding)) #we store in form of numpy array embedding
            y.append(student.get('student_id'))

    if len(X)==0:
        return 0
    #Now we are getting into the classifier (SVC from SVM)

    clf=SVC(kernel='linear', probability=True, class_weight='balanced')


    try:
        clf.fit(X,y)
    except ValueError:
        pass

    return {'clf':clf,'X':X,'y':y}

def train_classifier():
    st.cache_resource.clear()
    model_data=get_trained_model()
    return bool(model_data)



THRESHOLD = 0.45   # lower = stricter

def predict_attendance(image_np):
    encodings = get_face_embeddings(image_np)
    num_faces = len(encodings)
    detected = {}

    model = get_trained_model()
    if not model:
        return detected, [], num_faces

    clf, X, y = model['clf'], model['X'], model['y']
    all_ids = list(y)

    for enc in encodings:
        # Stage 1: SVM (needs 2+ students), otherwise the only student
        if len(set(y)) > 1:
            pred_id = clf.predict([enc])[0]
        else:
            pred_id = y[0]

        # Stage 2: Euclidean distance to that student's stored embedding
        dist = np.linalg.norm(np.array(X[y.index(pred_id)]) - enc)
        print("pred:", pred_id, "distance:", dist)

        if dist <= THRESHOLD:
            detected[pred_id] = True

    return detected, all_ids, num_faces



# #now predicting attendence:
# def predict_attendance(class_image_np):
#     encodings=get_face_embeddings(class_image_np)

#     detected_student={}

#     model_data=get_trained_model()

#     if not model_data:
#         return detected_student,[],len(encodings)

#     clf=model_data['clf']
#     X_train=model_data['X']
#     y_train=model_data['y']

#     all_students=sorted(list(set(y_train)))


#     for encoding in encodings:
#         if len(all_students)>= 2:
#             predicted_id= int(clf.predict([encoding])[0])
#         else:
#             predicted_id = int(all_students[0])

#         student_embedding = X_train[y_train.index(predicted_id)]

#         best_match_score = np.linalg.norm(student_embedding - encoding)

#         resemblance_threshold = 0.6

#         if best_match_score <= resemblance_threshold:
#             detected_student[predicted_id] = True
#     return detected_student, all_students, len(encodings)


    