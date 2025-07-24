# Penglai-PMP 文档

Penglai-PMP 是基于RISC-V架构的可信执行环境(TEE)系统，使用物理内存保护机制(PMP)和可扩展PMP(sPMP)硬件扩展来保护飞地实例。

## 文档导航

### 🚀 快速开始
- [概述](overview_zh.md) - 项目介绍、特性和版本信息
- [快速开始指南](user-guide/quick-start_zh.md) - 5分钟上手指南

### 🏗️ 系统架构
- [系统架构](architecture/system-architecture_zh.md) - 系统整体设计和组件关系
- [OpenSBI安全监控器](architecture/security-monitor_zh.md) - M-Mode安全监控器详解

### 🔒 安全机制
- [sPMP硬件扩展](security/spmp-extension_zh.md) - sPMP硬件特性详解

### 👨‍💻 开发指南
- [飞地接口使用指南](developer-guide/enclave-interface_zh.md) - 完整的接口说明和使用方法

### 📚 API参考
- [SBI接口参考](api-reference/sbi-interface_zh.md) - SBI接口详细说明

### 🔧 故障排除
- [常见问题解答](troubleshooting/common-issues_zh.md) - 常见问题和解决方案

## 版本信息

- **当前版本**: experimental (实验版本)
- **稳定性**: 实验阶段，建议用于研究和开发
- **生产就绪**: 推荐使用[Penglai-TVM](../Penglai-manual/User-Manual-TVM_zh.md)获取更多高级特性

## 硬件要求

- **架构**: RISC-V 64位
- **扩展**: RV64IMAC + sPMP扩展
- **虚拟化**: QEMU >= 5.2.0 (openEuler <= 20.03) 或 >= 8.0 (openEuler >= 22)
- **内存**: 建议 >= 2GB

## 获取帮助

如果您需要帮助或有任何问题，可以通过以下方式获取支持：

- **GitHub Issues**: [提交问题报告](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/issues)
- **GitHub Discussions**: [参与讨论](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/discussions)

## 相关资源

- **官方网站**: [https://penglai-enclave.github.io/](https://penglai-enclave.github.io/)
- **源代码**: [https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP)
- **论文**: [OSDI'21 Paper](https://www.usenix.org/conference/osdi21/presentation/feng)
- **TVM版本**: [Penglai-TVM](https://github.com/Penglai-Enclave/Penglai-Enclave-TVM)
