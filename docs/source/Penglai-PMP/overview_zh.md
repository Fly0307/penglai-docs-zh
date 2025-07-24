# Penglai-PMP 概述

## 简介

Penglai-PMP（基于sPMP扩展）是一个基于RISC-V架构的**可信执行环境(TEE, Trusted Execution Environment)**系统。该项目利用RISC-V的物理内存保护机制(PMP)以及可扩展PMP(sPMP)硬件扩展，为RISC-V平台提供安全、高性能和可扩展的隔离执行环境，保护关键应用和数据免受恶意软件和特权软件的攻击。

## 项目背景

随着云计算、边缘计算和物联网的快速发展，对计算安全性的需求日益增长。传统的软件隔离机制已无法满足高安全性要求的应用场景。硬件辅助的可信执行环境成为解决这一问题的重要技术手段。

Penglai项目最初基于BBL(Berkeley Boot Loader)实现，后来发展出基于OpenSBI的版本，以及更高级的TVM版本。Penglai-PMP是Penglai TEE系统的OpenSBI版本实现，专注于使用sPMP(scalable Physical Memory Protection)技术实现内存隔离。

## 核心特性

### 🔒 安全特性
- **硬件级内存隔离**: 基于RISC-V sPMP扩展实现物理内存保护
- **可信启动**: 支持飞地的度量启动和完整性验证
- **远程认证**: 提供基于硬件的远程认证机制
- **侧信道防护**: 实现缓存、定时等侧信道攻击防护

### ⚡ 性能特性
- **低开销上下文切换**: 优化的主机-飞地切换机制
- **零拷贝通信**: 高效的主机-飞地数据交换
- **可扩展内存保护**: 支持大量并发飞地
- **定时器中断处理**: 防止飞地长期占用CPU

### 🛠️ 易用特性
- **标准SBI接口**: 与OpenSBI深度集成，提供标准化接口
- **完整SDK支持**: 提供主机和飞地开发SDK
- **Demo应用**: 丰富的示例应用和测试用例
- **Docker支持**: 容器化的构建和开发环境

### 🌐 兼容特性
- **openEuler原生支持**: 专为openEuler RISC-V版本优化
- **多版本OpenSBI**: 支持OpenSBI 0.9/1.0/1.2/1.3
- **标准RISC-V**: 兼容标准RISC-V ISA和扩展
- **QEMU支持**: 完整的QEMU虚拟化支持

## 技术优势

### 相比其他TEE方案的优势

| 特性 | Penglai-PMP | Intel SGX | ARM TrustZone | RISC-V Keystone |
|------|-------------|-----------|---------------|------------------|
| 硬件依赖 | RISC-V sPMP | 专用硬件 | ARM专用 | 标准RISC-V |
| 内存保护 | 硬件PMP | 硬件加密 | MMU分区 | 标准PMP |
| 可扩展性 | 高 | 中 | 低 | 中 |
| 开源程度 | 完全开源 | 闭源 | 部分开源 | 开源 |
| 开发成本 | 低 | 高 | 中 | 中 |

### 技术创新点

1. **sPMP硬件扩展**: 扩展了RISC-V PMP机制，支持更多保护区域和细粒度控制
2. **分层安全架构**: M-Mode安全监控器 + S-Mode内核驱动 + U-Mode应用
3. **动态内存管理**: 支持飞地运行时内存分配和回收
4. **高效OCALL机制**: 优化的飞地-主机通信机制

## 应用场景

### 🏦 金融科技
- **密钥管理**: 在TEE中保护加密密钥和证书
- **交易处理**: 保护金融交易的机密性和完整性
- **风控计算**: 在安全环境中进行风险评估计算

### ☁️ 云计算
- **机密计算**: 保护云端计算过程中的数据隐私
- **多租户隔离**: 在共享硬件上实现强隔离
- **安全容器**: 为容器提供硬件级安全保护

### 🔬 科学计算
- **数据分析**: 保护敏感数据的分析过程
- **算法保护**: 防止专有算法泄露
- **协作计算**: 在不信任环境中进行安全协作

### 🌐 边缘计算
- **IoT安全**: 为物联网设备提供可信执行环境
- **边缘AI**: 保护AI模型和推理数据
- **工控安全**: 为工业控制系统提供安全保护

## 版本信息

### 当前版本状态
- **版本**: experimental (实验版本)
- **稳定性**: 实验阶段，建议用于研究和开发
- **生产就绪**: 推荐使用[Penglai-TVM](../Penglai-manual/User-Manual-TVM_zh.md)获取更多高级特性

### 硬件要求
- **架构**: RISC-V 64位
- **扩展**: RV64IMAC + sPMP扩展
- **虚拟化**: QEMU >= 5.2.0 (openEuler <= 20.03) 或 >= 8.0 (openEuler >= 22)
- **内存**: 建议 >= 2GB

### 软件支持
- **操作系统**: openEuler RISC-V版本
- **内核版本**: Linux 5.10+ (openEuler内核)
- **工具链**: RISC-V GNU工具链
- **容器**: Docker (用于构建环境)

### 真实硬件支持
- **Nuclei处理器**: 通过[Nuclei Linux SDK](https://github.com/Nuclei-Software/nuclei-linux-sdk/tree/dev_flash_penglai_spmp)支持
- **其他RISC-V处理器**: 需要sPMP硬件扩展支持

## 项目历史

### 发展历程
1. **2020年**: Penglai项目启动，基于BBL实现
2. **2021年**: 发表OSDI论文，提出可扩展内存保护机制
3. **2022年**: 推出OpenSBI版本，提高兼容性
4. **2023年**: 发布TVM版本，支持更多高级特性
5. **2024年**: 与openEuler深度集成，支持更多硬件平台

### 重要里程碑
- **论文发表**: [OSDI'21] Scalable Memory Protection in the PENGLAI Enclave
- **硬件支持**: 与Nuclei、StarFive等公司合作支持真实硬件
- **社区合作**: 与openEuler、OpenHarmony等社区深度合作
- **标准化**: 参与RISC-V sPMP标准制定

## 获取帮助

如果您需要帮助或有任何问题，可以通过以下方式获取支持：

- **文档**: 查阅本文档集合的其他部分
- **Issues**: 在[GitHub Issues](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/issues)中提交问题
- **讨论**: 参与[GitHub Discussions](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/discussions)
- **邮件**: 联系项目维护者

下一步建议阅读[快速开始指南](user-guide/quick-start_zh.md)来快速上手使用Penglai-PMP系统。
