# Penglai-PMP 快速开始指南

本指南将帮助您在5分钟内快速搭建和运行Penglai-PMP系统。

## 前置条件

在开始之前，请确保您的系统满足以下要求：

- **操作系统**: Linux (推荐Ubuntu 20.04+)
- **硬件**: x86_64主机用于交叉编译
- **内存**: 至少8GB可用内存
- **磁盘**: 至少20GB可用空间
- **网络**: 稳定的互联网连接

## 步骤1: 安装依赖

### 安装Docker
```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 重新登录或执行
newgrp docker
```

### 安装QEMU
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install qemu-system-misc qemu-utils

# 验证版本 (需要 >= 5.2.0)
qemu-system-riscv64 --version
```

### 安装Git
```bash
sudo apt install git
```

## 步骤2: 获取源码

```bash
# 克隆仓库
git clone https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP.git
cd Penglai-Enclave-sPMP

# 初始化子模块
git submodule update --init --recursive
```

## 步骤3: 下载openEuler镜像

```bash
# 下载openEuler 23.03镜像 (推荐)
wget https://mirror.iscas.ac.cn/openeuler-sig-riscv/openEuler-RISC-V/preview/openEuler-23.03-V1-riscv64/QEMU/openEuler-23.03-V1-base-qemu-preview.qcow2.zst

# 解压镜像
unzstd openEuler-23.03-V1-base-qemu-preview.qcow2.zst

# 重命名镜像
mv openEuler-23.03-V1-base-qemu-preview.qcow2 openEuler-2303-qemu-riscv64.qcow2
```

## 步骤4: 编译系统组件

### 4.1 编译OpenSBI
```bash
# 使用Docker编译OpenSBI 1.2 (适用于openEuler >= 23)
./docker_cmd.sh opensbi-1.2
```

### 4.2 编译U-Boot (openEuler >= 23)
```bash
# 获取u-boot子模块
git submodule update --init --recursive

# 编译u-boot
docker run -v $(pwd):/home/penglai/penglai-enclave -w /home/penglai/penglai-enclave --network=host --rm -it fly0307/penglai-enclave:v0.5 bash
# 在Docker容器内执行:
cd ./u-boot
make qemu-riscv64_smode_defconfig
make ARCH=riscv CROSS_COMPILE=riscv64-unknown-linux-gnu- -j$(nproc)
exit
```

### 4.3 编译SDK
```bash
# 编译SDK和Demo应用
./docker_cmd.sh docker
# 在Docker容器内执行:
cd sdk
PENGLAI_SDK=$(pwd) make -j8
exit
```

## 步骤5: 启动系统

### 5.1 启动openEuler虚拟机
```bash
# 启动虚拟机 (openEuler 2303 + OpenSBI 1.2)
./run_openeuler.sh -k 2303 -o 1.2
```

等待系统启动完成，您会看到openEuler的登录提示。

### 5.2 登录系统
```
用户名: root
密码: openEuler12#$
```

### 5.3 安装内核开发环境 (在虚拟机内执行)
```bash
# 在openEuler虚拟机内执行
dnf install -y kernel-devel kernel-source
```

## 步骤6: 编译和加载驱动

### 6.1 复制文件到虚拟机
在主机上打开新终端:
```bash
# 复制驱动源码到虚拟机
scp -P 12055 -r penglai-enclave-driver root@localhost:~/

# 复制Demo应用到虚拟机
scp -P 12055 sdk/demo/host/host root@localhost:~/
scp -P 12055 sdk/demo/prime/prime root@localhost:~/
```

### 6.2 编译驱动 (在虚拟机内执行)
```bash
# 进入驱动目录
cd ~/penglai-enclave-driver

# 修改Makefile以使用系统内核源码
sed -i 's|make -C ../openeuler-kernel/ ARCH=riscv M=$(PWD) modules|make -C /usr/lib/modules/$(shell uname -r)/build ARCH=riscv M=$(PWD) modules|' Makefile

# 编译驱动
make -j$(nproc)
```

### 6.3 加载驱动
```bash
# 加载Penglai内核模块
insmod penglai.ko

# 验证驱动加载成功
lsmod | grep penglai
ls -la /dev/penglai_enclave_dev
```

## 步骤7: 运行Demo

```bash
# 运行素数计算Demo
./host prime

# 预期输出类似:
# [Penglai Demo] Starting prime calculation enclave
# [Penglai Demo] Enclave returned: 25 primes found
```

## 验证安装

如果一切正常，您应该看到：

1. **系统启动成功**: openEuler系统正常启动到命令行
2. **驱动加载成功**: `penglai.ko`模块正常加载，设备文件存在
3. **Demo运行成功**: prime Demo能够正常执行并返回结果

## 故障排除

### 常见问题1: Docker权限错误
```bash
# 如果遇到Docker权限问题
sudo usermod -aG docker $USER
newgrp docker
# 或者重新登录
```

### 常见问题2: QEMU版本过低
```bash
# 检查QEMU版本
qemu-system-riscv64 --version

# 如果版本过低，需要从源码编译或使用更新的包
```

### 常见问题3: 子模块初始化失败
```bash
# 重新初始化子模块
git submodule deinit --all
git submodule update --init --recursive
```

### 常见问题4: 编译失败
```bash
# 清理并重新编译
make clean
./docker_cmd.sh opensbi-1.2
```

### 常见问题5: 虚拟机无法启动
```bash
# 检查镜像文件是否存在
ls -la openEuler-2303-qemu-riscv64.qcow2

# 检查OpenSBI固件是否编译成功
ls -la opensbi-1.2/build-oe/qemu-virt/platform/generic/firmware/
```

## 下一步

恭喜！您已经成功搭建了Penglai-PMP系统。接下来您可以：

1. **了解架构**: 阅读[系统架构文档](../architecture/system-architecture_zh.md)
2. **开发应用**: 查看[飞地开发指南](../developer-guide/enclave-development_zh.md)
3. **深入学习**: 学习[安全机制](../security/spmp-extension_zh.md)
4. **性能优化**: 参考[性能优化指南](../troubleshooting/performance-tuning_zh.md)

## 获取帮助

如果在快速开始过程中遇到问题，请：

1. **查看故障排除文档**: [常见问题](../troubleshooting/common-issues_zh.md)
2. **提交Issue**: [GitHub Issues](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/issues)
3. **加入讨论**: [GitHub Discussions](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/discussions)

## 时间估算

- **下载和安装依赖**: 10-15分钟
- **获取源码和镜像**: 15-20分钟
- **编译系统组件**: 10-15分钟
- **启动和配置系统**: 5-10分钟
- **运行Demo**: 2-3分钟

**总计**: 约45-60分钟 (取决于网络速度和机器性能)
