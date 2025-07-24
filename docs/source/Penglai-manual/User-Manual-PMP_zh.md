# Penglai-PMP用户手册

## 介绍

本文档介绍如何在Penglai-PMP中创建飞地，包括飞地参数的配置、飞地相关/主机相关接口的使用等。

Penglai-PMP利用物理内存保护机制(PMP)以及可扩展PMP(sPMP)硬件扩展来保护飞地实例。本手册涵盖了从环境搭建到应用开发的完整流程。

## 快速开始

### 环境要求

- **操作系统**: Linux (推荐Ubuntu 20.04+)
- **硬件**: x86_64主机用于交叉编译
- **内存**: 至少8GB可用内存
- **磁盘**: 至少20GB可用空间
- **网络**: 稳定的互联网连接

### 快速体验

```bash
# 1. 克隆仓库
git clone https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP.git
cd Penglai-Enclave-sPMP

# 2. 初始化子模块
git submodule update --init --recursive

# 3. 编译OpenSBI
./docker_cmd.sh opensbi-1.2

# 4. 启动系统
./run_openeuler.sh -k 2303 -o 1.2

# 5. 编译和运行Demo (在虚拟机内)
cd ~/penglai-enclave-driver && make && insmod penglai.ko
cd ~ && ./host prime
```

详细步骤请参考[快速开始指南](../Penglai-PMP/user-guide/quick-start_zh.md)。

## 系统架构

Penglai-PMP采用分层安全架构：

```
用户应用层 (User Layer)
├── Host应用 (Untrusted)
├── 飞地应用 (Trusted)
└── 普通应用 (Untrusted)

Penglai SDK

openEuler Linux Kernel

Penglai Enclave Driver (KO)

SBI Interface

OpenSBI + Penglai Security Monitor

sPMP Hardware Extension

RISC-V Hardware
```

详细架构说明请参考[系统架构文档](../Penglai-PMP/architecture/system-architecture_zh.md)。
