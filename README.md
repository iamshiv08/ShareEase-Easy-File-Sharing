
# 📂 ShareEase-Easy File Sharing

**ShareEase** is a Django-based secure file-sharing platform.
It allows users to upload files, set password protection, define download limits, and share files via unique codes or QR codes.
Files are automatically deleted after 48 hours or once the download limit is reached.

---

## ✨ Features

* 📤 **Upload Multiple Files** (auto-zipped if more than one)
* 🔑 **Optional Password Protection** for downloads
* ⏳ **Automatic Expiry** (48 hours after upload)
* 📉 **Download Limits** (set max downloads, or unlimited)
* 📲 **QR Code Generation** for easy sharing
* 🗂 **Unique 6-Digit Code** for accessing downloads
* 🔒 **Secure Password Hashing** (Django’s built-in hasher)
* 🗑 **Auto-clean Expired Files** from storage

---

## ⚙️ Setup

### 1. Run migrations

```sh
python manage.py makemigrations
python manage.py migrate
```

### 2. Create a superuser (for Django admin)

```sh
python manage.py createsuperuser
```

### 3. Run the development server

```sh
python manage.py runserver 0.0.0.0:8000
```

### 4. Run ngrok in another terminal

```sh
C:\ngrok\ngrok.exe http 8000
```

### 5. Access the app

* Local: [http://127.0.0.1:8000](http://127.0.0.1:8000)
* Public: Use the **HTTPS URL** provided by ngrok

---

## 🛠 Usage

### Uploading Files

1. Go to the home page `/`
2. Select one or multiple files (max **1GB total**)
3. (Optional) Enable password protection
4. (Optional) Set maximum downloads allowed
5. Upload → A unique **code** and **QR code** are generated

### Downloading Files

1. Visit the `/d/<code>/` link or scan the QR code
2. If password-protected → enter the password
3. Download individual files or a ZIP archive

---

## 📂 File Storage

* Uploaded files: `media/uploads/`
* Auto-generated ZIPs: `media/zips/`
* Files are **deleted after 48 hours** or when expired

---

## 📌 Notes

* Upload limit: **1GB per file, 1GB total**
* Passwords are **hashed** (not stored in plain text)
* Admin panel: [http://127.0.0.1:8000/admin](http://127.0.0.1:8000/admin)
* Ngrok must remain running for public access

---

## 🔮 Future Enhancements

* Email notifications with download links
* File previews (images, PDFs, text)
* User accounts to track uploads
* Cloud storage integration (AWS S3, GCP, Azure)

---

## 📜 License

This project is licensed under the **MIT License**.
