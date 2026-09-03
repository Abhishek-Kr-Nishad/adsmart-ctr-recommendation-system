FROM node:20-alpine

# Set working directory
WORKDIR /app

# Install package files
COPY frontend/package*.json /app/
RUN npm install

# Copy code
COPY frontend/ /app/

# Expose Vite default dev port
EXPOSE 5173

# Start dev server
CMD ["npm", "run", "dev", "--", "--host"]
