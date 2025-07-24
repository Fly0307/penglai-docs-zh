# 常见问题解答

本文档收集了Penglai-PMP使用过程中的常见问题和解决方案。

## 环境配置问题

### Q1: Docker权限错误

**问题描述**: 执行`./docker_cmd.sh`时出现权限错误
```
Got permission denied while trying to connect to the Docker daemon socket
```

**解决方案**:
```bash
# 方法1: 添加用户到docker组
sudo usermod -aG docker $USER
newgrp docker

# 方法2: 重新登录系统
logout
# 重新登录

# 方法3: 临时使用sudo
sudo ./docker_cmd.sh opensbi-1.2

# 验证修复  
docker run hello-world
```

### Q2: QEMU版本过低

**问题描述**: 启动虚拟机时提示QEMU版本不支持
```
qemu-system-riscv64: unsupported machine type
```

**解决方案**:
```bash
# 检查当前版本
qemu-system-riscv64 --version

# Ubuntu/Debian升级
sudo apt update
sudo apt install qemu-system-misc

# 如果包管理器版本仍然过低，从源码编译
git clone https://github.com/qemu/qemu.git
cd qemu
git checkout stable-8.0
./configure --target-list=riscv64-softmmu
make -j$(nproc)
sudo make install
```

### Q3: 交叉编译工具链缺失

**问题描述**: 编译时找不到RISC-V工具链
```
riscv64-unknown-linux-gnu-gcc: command not found
```

**解决方案**:
```bash
# 检查PATH设置
echo $PATH | grep riscv

# 下载预编译工具链
wget https://github.com/sifive/freedom-tools/releases/download/v2020.12.0/riscv64-unknown-elf-toolchain-10.2.0-2020.12.8-x86_64-linux-ubuntu14.tar.gz

# 解压并设置PATH
sudo tar -xzf riscv64-unknown-elf-toolchain-*.tar.gz -C /opt/
echo 'export PATH=/opt/riscv64-unknown-elf-toolchain-*/bin:$PATH' >> ~/.bashrc
source ~/.bashrc

# 验证安装
riscv64-unknown-linux-gnu-gcc --version
```

## 编译构建问题

### Q4: 子模块初始化失败

**问题描述**: git子模块下载失败或不完整
```
fatal: unable to access 'https://github.com/xxx': Failed to connect
```

**解决方案**:
```bash
# 方法1: 使用HTTP替代git协议
git config --global url."https://".insteadOf git://

# 方法2: 手动重新初始化
git submodule deinit --all
git submodule update --init --recursive

# 方法3: 使用镜像站点
git config --global url."https://mirror.ghproxy.com/https://github.com".insteadOf "https://github.com"

# 方法4: 单独初始化失败的子模块
cd problem_submodule
git remote -v
git pull origin master
```

### Q5: OpenSBI编译失败

**问题描述**: OpenSBI编译过程中出现错误
```
Error: CROSS_COMPILE is not set
```

**解决方案**:
```bash
# 确保设置了交叉编译器
export CROSS_COMPILE=riscv64-unknown-linux-gnu-

# 清理并重新编译
cd opensbi-1.2
make clean
make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y FW_PAYLOAD_PATH=../u-boot/u-boot.bin

# 如果仍然失败，检查依赖
sudo apt install build-essential device-tree-compiler
```

### Q6: 内核驱动编译失败

**问题描述**: 内核驱动编译时找不到内核头文件
```
No rule to make target 'modules'
```

**解决方案**:

**对于openEuler < 23**:
```bash
# 确保内核已编译
cd openeuler-kernel
make ARCH=riscv CROSS_COMPILE=riscv64-unknown-linux-gnu- -j$(nproc)

# 编译驱动
cd ../penglai-enclave-driver
make ARCH=riscv CROSS_COMPILE=riscv64-unknown-linux-gnu- \
     -C ../openeuler-kernel/ M=$(PWD) modules
```

**对于openEuler >= 23**:
```bash
# 在虚拟机内安装内核开发包
dnf install -y kernel-devel kernel-source

# 修改Makefile
sed -i 's|../openeuler-kernel/|/usr/lib/modules/$(shell uname -r)/build|' Makefile

# 编译驱动
make -j$(nproc)
```

### Q7: SDK编译链接错误

**问题描述**: SDK编译时出现链接错误
```
undefined reference to `xxx`
```

**解决方案**:
```bash
# 检查SDK环境变量
export PENGLAI_SDK=$(pwd)/sdk

# 清理并重新编译
cd sdk
make clean
make -j$(nproc)

# 检查链接库
ls -la lib/
ldd demo/host/host 2>/dev/null || echo "静态链接"

# 如果是静态链接问题
make STATIC=1 -j$(nproc)
```

## 运行时问题

### Q8: 虚拟机启动失败

**问题描述**: openEuler虚拟机无法启动
```
qemu-system-riscv64: Could not open 'xxx.qcow2': No such file or directory
```

**解决方案**:
```bash
# 检查镜像文件是否存在
ls -la openEuler-*.qcow2

# 重新下载镜像
wget https://mirror.iscas.ac.cn/openeuler-sig-riscv/openEuler-RISC-V/preview/openEuler-23.03-V1-riscv64/QEMU/openEuler-23.03-V1-base-qemu-preview.qcow2.zst

# 解压镜像
unzstd openEuler-23.03-V1-base-qemu-preview.qcow2.zst

# 重命名镜像
mv openEuler-23.03-V1-base-qemu-preview.qcow2 openEuler-2303-qemu-riscv64.qcow2

# 检查脚本参数
./run_openeuler.sh -k 2303 -o 1.2
```

### Q9: 驱动加载失败

**问题描述**: 内核模块加载失败
```
insmod: ERROR: could not insert module penglai.ko: Invalid module format
```

**解决方案**:
```bash
# 检查模块信息
modinfo penglai.ko

# 检查内核版本匹配
uname -r
modinfo penglai.ko | grep vermagic

# 如果版本不匹配，重新编译驱动
cd ~/penglai-enclave-driver
make clean
make -j$(nproc)

# 强制加载 (不推荐)
insmod penglai.ko force=1
```

### Q10: 设备文件不存在

**问题描述**: 驱动加载后设备文件不存在
```
ls: cannot access '/dev/penglai_enclave_dev': No such file or directory
```

**解决方案**:
```bash
# 检查驱动是否真正加载
lsmod | grep penglai
dmesg | grep -i penglai

# 手动创建设备文件 (临时方案)
major=$(grep penglai_enclave_dev /proc/devices | awk '{print $1}')
sudo mknod /dev/penglai_enclave_dev c $major 0
sudo chmod 666 /dev/penglai_enclave_dev

# 检查udev规则
ls -la /etc/udev/rules.d/
```

### Q11: Demo运行失败

**问题描述**: 运行示例程序时失败
```
./host prime
Segmentation fault
```

**解决方案**:
```bash
# 检查依赖库
ldd host 2>/dev/null || echo "静态链接"

# 检查设备权限
ls -la /dev/penglai_enclave_dev

# 使用调试器定位问题
gdb ./host
(gdb) run prime
(gdb) bt

# 检查系统日志
dmesg | tail -20
journalctl -xe

# 尝试简单测试
echo "test" > /dev/null  # 基本权限测试
```

## 性能问题

### Q12: 飞地创建很慢

**问题描述**: 飞地创建耗时过长

**解决方案**:
```bash
# 检查系统资源
free -h
top

# 检查是否启用了调试模式
# 关闭调试输出可以提升性能
echo 0 > /proc/sys/kernel/printk

# 检查虚拟机配置
# 确保分配了足够的CPU和内存
qemu-system-riscv64 -smp 4 -m 2G ...

# 监控创建过程
time ./host prime
strace -tt ./host prime 2>&1 | grep -E "(mmap|ioctl)"
```

### Q13: OCALL延迟高

**问题描述**: OCALL调用延迟很高

**解决方案**:
```bash
# 减少OCALL频率
# 批量处理多个操作

# 检查Host端处理逻辑
# 确保OCALL处理函数高效

# 使用异步OCALL
# 避免阻塞等待

# 监控OCALL性能
perf stat ./host prime
```

## 调试问题

### Q14: 如何启用调试输出

**问题描述**: 需要查看详细的调试信息

**解决方案**:
```bash
# 内核驱动调试
# 编辑penglai-enclave-driver.h
#define PENGLAI_DEBUG

# 重新编译驱动
make clean && make

# OpenSBI调试
# 编译时添加DEBUG=1
make DEBUG=1 -j$(nproc)

# 查看内核日志
dmesg -w

# 查看syslog
tail -f /var/log/syslog

# 调整日志级别
echo 8 > /proc/sys/kernel/printk
```

### Q15: 如何使用GDB调试

**问题描述**: 需要调试用户态程序

**解决方案**:
```bash
# 编译调试版本
make DEBUG=1

# 在主机上调试Host程序
gdb ./host
(gdb) set args prime
(gdb) break main
(gdb) run

# 调试QEMU中的程序
# 启动QEMU时添加GDB服务器
qemu-system-riscv64 -s -S ...

# 在另一个终端连接
riscv64-unknown-elf-gdb
(gdb) target remote :1234
(gdb) continue
```

## 兼容性问题

### Q16: openEuler版本兼容性

**问题描述**: 不同openEuler版本的兼容性问题

**解决方案**:
```bash
# 查看当前openEuler版本
cat /etc/os-release

# 选择合适的OpenSBI版本
# openEuler <= 20.03 -> opensbi-0.9
# openEuler 22.03 -> opensbi-1.0
# openEuler >= 23.03 -> opensbi-1.2

# 使用正确的构建脚本
./run_openeuler.sh -k 2003 -o 0.9  # 老版本
./run_openeuler.sh -k 2303 -o 1.2  # 新版本
```

### Q17: 硬件平台兼容性

**问题描述**: 在真实硬件上运行时的问题

**解决方案**:
```bash
# 检查硬件是否支持sPMP
cat /proc/cpuinfo | grep -i pmp

# 使用Nuclei平台特定版本
git clone https://github.com/Nuclei-Software/nuclei-linux-sdk.git
cd nuclei-linux-sdk
git checkout dev_flash_penglai_spmp

# 调整内存配置
# 根据实际硬件内存大小调整参数
```

## 错误代码说明

### 常见错误代码

| 错误代码 | 含义 | 解决方案 |
|----------|------|----------|
| -1 | 一般错误 | 检查参数和系统状态 |
| -2 | 内存不足 | 增加可用内存或减少飞地大小 |
| -3 | 需要重试 | 稍后重试操作 |
| -12 | 内存分配失败 | 释放内存或重启系统 |
| -22 | 参数无效 | 检查传入参数的有效性 |

### 系统调用错误

```bash
# 查看系统调用错误
strace ./host prime 2>&1 | grep -E "= -1"

# 查看errno含义
perror "Operation not permitted"

# 检查系统限制
ulimit -a
cat /proc/sys/kernel/pid_max
```

## 获取更多帮助

### 日志收集

创建问题报告时，请收集以下信息：

```bash
#!/bin/bash
# 问题诊断脚本

echo "=== 系统信息 ==="
uname -a
cat /etc/os-release

echo "=== 硬件信息 ==="
cat /proc/cpuinfo | head -20
free -h

echo "=== QEMU版本 ==="
qemu-system-riscv64 --version

echo "=== 工具链版本 ==="
riscv64-unknown-linux-gnu-gcc --version 2>/dev/null || echo "工具链未安装"

echo "=== Docker状态 ==="
docker --version
docker ps

echo "=== 驱动状态 ==="
lsmod | grep penglai
ls -la /dev/penglai_enclave_dev 2>/dev/null || echo "设备文件不存在"

echo "=== 最近日志 ==="
dmesg | tail -20

echo "=== 构建状态 ==="
ls -la opensbi-*/build-*/qemu-virt/platform/generic/firmware/fw_payload.* 2>/dev/null || echo "OpenSBI未构建"
ls -la penglai-enclave-driver/penglai.ko 2>/dev/null || echo "驱动未构建"
ls -la sdk/demo/host/host 2>/dev/null || echo "SDK未构建"
```

### 联系方式

如果问题仍然无法解决，请通过以下方式寻求帮助：

1. **GitHub Issues**: [提交问题报告](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/issues)
2. **GitHub Discussions**: [参与讨论](https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/discussions)

### 社区资源

- **官方文档**: [https://penglai-doc.readthedocs.io/](https://penglai-doc.readthedocs.io/)
- **论文**: [OSDI'21 Paper](https://www.usenix.org/conference/osdi21/presentation/feng)
- **相关项目**: [Penglai-TVM](https://github.com/Penglai-Enclave/Penglai-Enclave-TVM)

请在提交问题时提供详细的错误信息、系统环境和重现步骤，这样能帮助开发者更快地定位和解决问题。
