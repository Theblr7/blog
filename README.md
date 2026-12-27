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

On GitHub Pages, the site starts in browser-only mode:

- Posts can be uploaded and stored in IndexedDB in the current browser.
- Uploads are not published to the repository and are not shared between devices.
- Login is unavailable because Pages cannot execute `server.py`.
