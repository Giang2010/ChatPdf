# Base image Node.js
FROM node:20

# Thư mục làm việc
WORKDIR /app

# Copy package.json và cài dependencies
COPY package*.json ./
RUN npm install

# Copy toàn bộ code frontend
COPY . .

# Mặc định chạy React
CMD ["npm", "start"]
