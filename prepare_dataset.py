import os
import shutil
import pandas as pd

# =========================
# PATHS
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_PATH = os.path.join(BASE_DIR, "full_df.csv")
IMAGE_DIR = os.path.join(BASE_DIR, "preprocessed_images")
OUTPUT_DIR = os.path.join(BASE_DIR, "dataset/train")

# =========================
# CLASSES
# =========================
classes = ["Normal", "Cataract", "Glaucoma", "Diabetic_Retinopathy"]

for c in classes:
    os.makedirs(os.path.join(OUTPUT_DIR, c), exist_ok=True)

# =========================
# LOAD CSV
# =========================
df = pd.read_csv(CSV_PATH)
df = df.dropna()

print("CSV loaded:", df.shape)

# =========================
# CREATE LABEL
# =========================
def get_label(row):
    if row["N"] == 1:
        return "Normal"
    elif row["C"] == 1:
        return "Cataract"
    elif row["G"] == 1:
        return "Glaucoma"
    elif row["D"] == 1:
        return "Diabetic_Retinopathy"
    else:
        return None

df["label"] = df.apply(get_label, axis=1)
df = df.dropna()

print(df["label"].value_counts())

# =========================
# COPY IMAGES
# =========================
copied = 0
missing = 0

for _, row in df.iterrows():
    img_name = row["filename"]
    label = row["label"]

    src = os.path.join(IMAGE_DIR, img_name)
    dst = os.path.join(OUTPUT_DIR, label, img_name)

    if os.path.exists(src):
        shutil.copy(src, dst)
        copied += 1
    else:
        missing += 1

print("\nDONE")
print("Copied:", copied)
print("Missing:", missing)