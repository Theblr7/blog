# blog
txt file upload and download, online on github. 

## Local secure login

Copy `.env.example` to `.env` and set `BLOG_ID` and `BLOG_PASSWORD`.
Never commit `.env`.

Run locally:

```sh
python server.py
```

Open `http://localhost:3000`.

GitHub Pages is static and cannot run the server-side login endpoint or keep credentials secret.
