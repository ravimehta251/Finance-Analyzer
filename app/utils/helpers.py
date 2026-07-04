import os
import uuid


# Save the uploaded file to the uploads folder and return the path
def save_upload_file(file, upload_dir="uploads"):
    # make sure the uploads folder exists
    os.makedirs(upload_dir, exist_ok=True)

    # give the file a unique name so two uploads don't overwrite each other
    unique_name = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(upload_dir, unique_name)

    # write the file content to disk
    with open(file_path, "wb") as f:
        content = file.file.read()
        f.write(content)

    return file_path
