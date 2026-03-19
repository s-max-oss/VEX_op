# 部署指南

## 本地测试

由于这是一个纯HTML/JavaScript应用，您可以直接在浏览器中打开 `index.html` 文件进行本地测试。

## 公网部署方法

### 方法1：使用GitHub Pages

1. **创建GitHub仓库**
   - 登录GitHub，创建一个新的仓库
   - 将 `index.html` 文件上传到仓库

2. **启用GitHub Pages**
   - 进入仓库设置
   - 找到 "Pages" 选项
   - 选择 "main" 分支作为源
   - 点击 "Save"
   - 等待几分钟，GitHub会生成访问URL

### 方法2：使用Vercel

1. **访问Vercel官网** (https://vercel.com)
2. **注册/登录账号**
3. **导入项目**
   - 选择 "Import Project"
   - 选择 "GitHub" 或直接上传文件
   - 按照提示完成部署

### 方法3：使用Netlify

1. **访问Netlify官网** (https://www.netlify.com)
2. **注册/登录账号**
3. **部署网站**
   - 选择 "Deploy with GitHub"
   - 或直接拖放 `index.html` 文件到上传区域

## 数据共享说明

当前版本使用浏览器的 `localStorage` 存储数据，这意味着：

- 数据仅存储在本地浏览器中
- 不同设备间数据不共享
- 清除浏览器缓存会丢失数据

## 实现数据共享的方案

要实现不同电脑通过公网访问并共享数据，您需要：

### 方案1：使用Firebase

1. **创建Firebase项目**
   - 访问 https://console.firebase.google.com/
   - 创建新项目
   - 启用 "Authentication" 和 "Firestore Database"

2. **修改代码**
   - 在HTML文件中添加Firebase SDK
   - 将localStorage存储改为Firebase Firestore

### 方案2：使用后端服务器

1. **搭建后端服务**
   - 使用Node.js + Express + MongoDB
   - 部署到Heroku或其他云服务

2. **修改前端代码**
   - 将localStorage操作改为API调用

## 安全注意事项

- 当前版本的密码存储为明文，仅用于演示
- 生产环境应使用密码哈希和HTTPS
- 公网部署时应添加适当的访问控制
