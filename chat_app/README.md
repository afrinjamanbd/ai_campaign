# Chat App (React + Vite + Tailwind)


## 📦 Project Setup

### 1. Install dependencies

```bash
npm install
```

### 2. Start development server

```bash
npm run dev
```

The app will run at:

```
http://localhost:5173
```

---


## 🐳 Docker Usage

### Development (with hot reload + Tailwind JIT)

Build image:

```bash
docker build -t chat_app .
```

Run container:

```bash
docker run -p 5173:5173 chat_app
```

Visit: [http://localhost:5173](http://localhost:5173)

---

## How to use
* Make sure a websocket connection is active on `ws://localhost:8000/ws/credentials/`
* Select data source & channels
* add a message and press 
* wait for the service to generate a dynamic campaign

## 📂 Scripts

* `npm run dev` → Start development server with Vite
* `npm run build` → Build app for production
* `npm run preview` → Preview production build locally
* `npm run lint` → Run ESLint checks
* `npm run tailwind:init` → Initialize Tailwind config

---

## 🤝 Contributing

1. Fork this repo
2. Create a new branch `feature/your-feature`
3. Commit your changes
4. Push to your branch
5. Open a Pull Request

---

## 📜 License

This project is licensed under the MIT License.
