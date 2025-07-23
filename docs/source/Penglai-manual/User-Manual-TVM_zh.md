# Penglai-TVM用户手册

### 介绍

本文档介绍如何在Penglai-TVM中创建或自定义飞地，例如如何在Penglai SDK中配置飞地参数以及每个飞地端/主机端接口的用法等。

Penglai-TVM是RISC-V上的一个可扩展飞地系统，它实现了细粒度和可扩展的内存管理。我们利用RISC-V的特性：Trap Virtual Memory (TVM)以纯软件设计实现了Guard Page Table（保护页表）。关于Guard Page Table的更多详细信息可以在我们的[OSDI论文](https://ipads.se.sjtu.edu.cn/zh/publications/FengOSDI21-preprint.pdf)中找到。

### 文件结构

```shell
# Penglai TVM版本，RISC-V上的纯软件飞地设计。
.
├── conf                  // Linux和Buildroot的配置
├── copy-files            // 将文件复制到ramfs中
├── docker_cmd.sh         // Docker命令文件
├── docs                  // Penglai的文档  
├── LICENSE               // Penglai的许可证
├── Makefile              // Makefile  
├── penglai-buildroot     // Penglai buildroot
├── Penglai-Linux-TVM     // Penglai Linux内核 (5.10.2)
├── Penglai-Opensbi-TVM   // Penglai Opensbi，包括安全监控器和加密库
├── penglai-qemu          // 支持sPMP扩展的RISC-V QEMU
├── Penglai-sdk-TVM       // Penglai SDK，演示和内核驱动 
├── README.md             // Penglai README 
├── scripts				        // 构建和运行qemu的脚本	
└── work                  // 构建目标文件，包括linux内核和buildroot 
```

Penglai有三个关键子模块：Linux（支持Guard Page Table）、SDK（主机和飞地库以及飞地驱动）和Opensbi（包括安全监控器）。

### 主机端接口

#### 飞地管理接口

+ **PLenclave_init**

  ```c
  int PLenclave_init(struct PLenclave *PLenclave)
  ```

  + 描述：此函数用于初始化飞地元数据。
  + 参数：
    + PLenclave：主机程序中使用的飞地结构。

+ **PLenclave_create**

  ```c
  int PLenclave_create(struct PLenclave* PLenclave, struct elf_args* u_elffile, struct enclave_args* u_param)
  ```

  + 描述：使用给定参数和飞地文件创建飞地。
  + 参数：
    + PLenclave：主机程序中使用的飞地结构。
    + u_elffile：创建的飞地的elf文件结构。
    + u_param：用户给定的创建飞地的参数。

+ **PLenclave_run**

  ```c
  int PLenclave_run(struct PLenclave *PLenclave)
  ```

  + 描述：运行飞地，此函数不会返回，除非（1）飞地完成、停止或销毁，（2）飞地触发需要在用户模式（主机）中处理的ocall。
  + 参数：
    + PLenclave：主机程序中使用的飞地结构。

+ **PLenclave_attest**

  ```c
  int PLenclave_attest(struct PLenclave *PLenclave, uintptr_t nonce)
  ```

  + 描述：根据给定的随机数获取证明报告。
  + 参数：
    + PLenclave：主机程序中使用的飞地结构。
    + nonce：证明随机数。

+ **PLenclave_stop**

  ```c
  int PLenclave_stop(struct PLenclave *PLenclave)
  ```

  + 描述：停止正在运行的飞地。主机可以强制停止正在运行的飞地，因此来自不受信任主机的DoS攻击不在讨论范围内。
  + 参数：
    + PLenclave：主机程序中使用的飞地结构。

+ **PLenclave_resume**

  ```c
  int PLenclave_resume(struct PLenclave *PLenclave)
  ```

  + 描述：恢复已停止的飞地。飞地可以从上次退出的点继续运行。
  + 参数：
    + PLenclave：主机程序中使用的飞地结构。
  
+ **PLenclave_destroy**
