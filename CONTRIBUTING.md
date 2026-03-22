# Contributing to AI News Publisher

感谢你对本项目的兴趣！我们欢迎各种形式的贡献，包括 bug 报告、功能建议、代码修改等。

## 如何贡献

### 报告 Bug

如果你发现了 bug，请通过 GitHub Issues 报告，包含以下信息：

- 清晰的 bug 描述
- 复现步骤
- 预期行为和实际行为
- 环境信息（操作系统、Python 版本等）

### 提出新功能

欢迎提出新功能建议！请通过 Git Issues 提交，包含：

- 详细的功能描述
- 使用场景
- 可能的实现方案

### 提交 Pull Request

1. Fork 本仓库
2. 创建功能分支：`git checkout -b feature/your-feature`
3. 进行修改并提交：`git commit -m 'Add some feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 创建 Pull Request

### 开发环境设置

```bash
# 克隆仓库
git clone https://github.com/your-username/generate-news.git
cd generate-news

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 复制环境变量模板
cp .env.example .env
# 编辑 .env 填入你的配置

# 运行程序
python main.py
```

### 代码规范

- 使用 4 空格缩进
- 遵循 PEP 8 Python 代码风格
- 为新功能添加适当的注释
- 确保代码可读性

## 行为准则

请保持友好和包容的交流环境。我们期待每一位贡献者都能尊重他人，共同维护一个积极的开源社区。

## 问题解答

如果有任何问题，欢迎通过 GitHub Issues 提问。
