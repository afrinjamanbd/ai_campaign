FROM node:20-alpine

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json* ./
RUN npm install

# Copy all source code
COPY . .

# Expose Vite dev server
EXPOSE 5173

# Run Vite dev server
CMD ["npm", "run", "dev", "--", "--host"]



