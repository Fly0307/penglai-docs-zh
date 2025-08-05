安全模型
========

基于RISC-V的蓬莱Enclave提供了一个基于sPMP（可扩展物理内存保护）技术的健壮的安全模型。本文介绍了蓬莱飞地系统提供的安全架构、信任边界、威胁模型和安全保障。

Penglai的安全模型建立在四个基本原则之上：

1. **强隔离性**：硬件强制隔离飞地与不受信任的环境之间的边界
2. **最小可信计算基（TCB）**：通过小型、明确定义的TCB限制攻击面
3. **验证**：飞地身份和完整性的加密证明
4. **安全通信**：保护飞地交互的通道

信任架构
--------

Penglai的安全架构由多个层级组成，每个层级具有不同的安全职责：

.. code-block:: text

   不受信任的应用程序
           |
   主机OS内核
           |
   Penglai驱动程序
           |
   带Penglai扩展的OpenSBI
           |
   安全监视器M模式
           |
   飞地U模式

信任边界建立在OpenSBI层，该层运行在特权机器模式（M模式）并利用sPMP强制内存隔离。

参考：`sbi_ecall_penglai.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/lib/sbi/sbi_ecall_penglai.c>`_

基于sPMP的内存保护
------------------

Penglai安全模型的核心是sPMP机制，这是RISC-V标准PMP的扩展，提供可扩展的内存保护：

1. **硬件强制边界**：sPMP配置具有特定访问权限的内存区域，由硬件强制执行
2. **细粒度控制**：每个飞地都有自己的受保护内存区域，其他飞地或主机系统无法访问
3. **动态内存管理**：在飞地生命周期内，内存可以安全地分配、扩展和回收

sPMP实现确保即使是特权软件（如OS内核）也无法访问飞地的受保护内存，创建了一个硬件强制执行的安全边界。

参考：`penglai-enclave-page.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave-page.h>`_

飞地生命周期安全
----------------

Penglai在整个飞地生命周期内强制执行安全措施：

创建
^^^^

为飞地分配并初始化安全内存。使用sPMP配置访问权限，以将此内存与系统其余部分隔离。

.. code-block:: c

   enclave_t* create_enclave(int total_pages) {
       // 通过SBI调用分配安全内存
       ret = SBI_CALL_1(SBI_SM_ALLOC_ENCLAVE_MEM, __pa(require_sec_memory));
       // ...
   }

验证
^^^^

飞地可以通过验证证明其身份和完整性，允许依赖方验证他们正在与合法飞地进行通信。

.. code-block:: c

   case SBI_ATTEST_ENCLAVE:
       ret = sm_attest_enclave(regs->a0, regs->a1, regs->a2);
       break;

执行
^^^^

当飞地运行时，Penglai切换到飞地的执行上下文并确保内存隔离得以维持。飞地以用户权限（U模式）执行，而安全监视器保持在机器模式（M模式）。

.. code-block:: c

   case SBI_RUN_ENCLAVE:
       ret = sm_run_enclave((uintptr_t *)regs, regs->a0);
       break;

销毁
^^^^

当飞地被销毁时，其所有安全内存都会被清理并回收，防止数据泄露。

.. code-block:: c

   int destroy_enclave(enclave_t* enclave) {
       // ...
       enclave_mem_destroy(enclave_mem);
       // ...
   }

攻击面和威胁模型
----------------

Penglai的安全模型应对了几个关键威胁：

1. **特权软件攻击**：防范恶意或受损的OS内核
2. **内存攻击**：防止未授权访问飞地内存
3. **侧信道攻击**：针对时间和缓存侧信道的缓解策略
4. **物理攻击**：对某些物理攻击的防御考虑

安全通信
--------

Penglai通过OCALLs（从飞地到主机的调用）和ECALLs（从主机到飞地的调用）支持飞地与外部世界之间的安全通信：

.. code-block:: c

   case SBI_ENCLAVE_OCALL:
       ret = sm_enclave_ocall((uintptr_t *)regs, regs->a0, regs->a1, regs->a2);
       break;

通信通道旨在保持安全属性，同时允许必要的交互。

内存管理安全
------------

内存管理是Penglai安全模型的关键方面：

安全内存分配
^^^^^^^^^^^^

.. code-block:: c

   case SBI_ALLOC_ENCLAVE_MM:
       ret = sm_alloc_enclave_mem(regs->a0);
       break;

通过安全监视器调用为飞地分配内存，建立适当的隔离。

参考：`sbi_ecall_penglai.c#L37-L39 <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/lib/sbi/sbi_ecall_penglai.c#L37-L39>`_

内存权限
^^^^^^^^

飞地内存受特定权限标志保护：

.. code-block:: c

   #define ENCLAVE_USER_PAGE PTE_D | PTE_A | PTE_R | PTE_X | PTE_W | PTE_U
   #define ENCLAVE_STACK_PAGE PTE_D | PTE_A | PTE_R | PTE_W | PTE_U

飞地内的不同内存区域根据其用途具有适当的权限。

参考：`penglai-enclave-page.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave-page.h>`_

威胁模型详细分析
^^^^^^^^^^^^^^^^

信任边界
^^^^^^^^

Penglai的信任边界如下：

**可信组件：**

- RISC-V硬件（CPU、内存控制器）
- PMP/sPMP硬件机制
- 安全监控器（在OpenSBI中）
- 飞地应用程序本身

**不可信组件：**

- 宿主操作系统（Linux/OpenEuler）
- 设备驱动程序
- 其他用户空间应用程序
- 系统管理软件

威胁类型
^^^^^^^^

系统防护以下威胁：

1. **特权软件攻击**

   - 恶意或被攻陷的操作系统
   - 恶意内核模块
   - 系统管理程序攻击

2. **内存攻击**

   - 直接内存访问攻击
   - 缓冲区溢出攻击
   - 内存扫描攻击

3. **侧信道攻击**

   - 时序攻击
   - 缓存攻击
   - 功耗分析攻击

4. **物理攻击**

   - 内存倾倒攻击
   - 硬件调试接口攻击
   - 冷启动攻击

不在威胁模型范围内
^^^^^^^^^^^^^^^^^^

以下攻击不在当前威胁模型范围内：

- 硬件级别的Trojan攻击
- 供应链攻击
- 物理篡改硬件
- 微架构攻击（如Spectre/Meltdown）

安全假设
^^^^^^^^

硬件假设
^^^^^^^^

1. **PMP/sPMP机制正确实现** ：硬件正确执行内存保护策略
2. **CPU完整性** ：处理器按预期执行指令
3. **内存完整性** ：内存系统保持数据完整性
4. **随机数生成** ：硬件提供安全的随机数源

软件假设
^^^^^^^^

1. **安全监控器正确性** ：OpenSBI中的安全监控器实现正确
2. **密码学原语安全性** ：使用的加密算法安全实现
3. **飞地应用程序行为** ：飞地应用程序不包含恶意代码

保护机制
^^^^^^^^

硬件级保护
^^^^^^^^^^

**PMP（物理内存保护）**

.. code-block:: text

   PMP配置示例：
   - 地址范围：0x80000000 - 0x80100000
   - 权限：读、写、执行
   - 模式：TOR（范围顶部）
   - 锁定：是

**sPMP（监督PMP）扩展**

- 允许动态配置内存保护区域
- 支持细粒度权限控制
- 提供多级权限管理

软件级保护
^^^^^^^^^^

**安全监控器保护**

1. **上下文隔离** ：严格隔离宿主和飞地上下文
2. **状态保护** ：安全地保存和恢复执行状态
3. **参数验证** ：验证所有SBI调用参数

**内存管理保护**

1. **地址空间隔离** ：每个飞地拥有独立的地址空间
2. **页表保护** ：保护飞地页表不被篡改
3. **内存清零** ：销毁飞地时清零敏感内存

安全保证和局限性
----------------

保证
^^^^

.. list-table:: 安全属性表
   :header-rows: 1
   :widths: 15 30 25

   * - 安全属性
     - 描述
     - 实现机制
   * - 内存隔离
     - 飞地内存不能被其他软件访问
     - sPMP硬件强制
   * - 代码完整性
     - 飞地代码一旦加载后不能被修改
     - 只读代码页由sPMP保护
   * - 数据机密性
     - 飞地数据保持私密
     - 受控的隔离内存区域
   * - 验证
     - 能够证明飞地身份
     - 加密验证协议

机密性保证
^^^^^^^^^^

1. **数据机密性** ：飞地内存内容对外部不可见
2. **代码机密性** ：飞地代码逻辑受到保护
3. **执行轨迹机密性** ：飞地执行流程不泄露

完整性保证
^^^^^^^^^^

1. **代码完整性** ：飞地代码不被篡改
2. **数据完整性** ：飞地数据不被恶意修改
3. **执行完整性** ：飞地按预期执行

可用性保证
^^^^^^^^^^

1. **资源保护** ：飞地资源不被恶意消耗
2. **执行保证** ：飞地能够正常执行
3. **服务连续性** ：系统服务持续可用

局限性
^^^^^^

1. **侧信道漏洞**：可能暴露于时间、缓存和其他侧信道攻击
2. **物理攻击抵抗**：对复杂物理攻击的保护有限
3. **可信计算基**：安全性依赖于OpenSBI和安全监视器实现的正确性

开发者最佳实践
--------------

为了最大化Penglai Enclave的安全效益：

1. **最小化飞地代码**：保持飞地内的代码尽可能小，以减少攻击面
2. **清理输入**：始终验证来自不受信任世界的所有输入
3. **避免侧信道泄露**：对敏感操作使用恒定时间算法
4. **安全数据处理**：最小化受信任和不受信任区域之间的数据移动
5. **内存管理**：在飞地内小心处理内存管理，防止泄露

与其他安全功能的集成
--------------------

Penglai可以与其他安全技术结合使用：

1. **安全启动**：确保从启动到飞地执行的系统完整性
2. **远程验证**：允许远程验证飞地完整性
3. **安全存储**：保护飞地使用的持久数据

安全接口
^^^^^^^^

SBI安全接口
^^^^^^^^^^^

所有SBI调用都经过严格的安全检查：

.. code-block:: c

   // SBI调用安全检查示例
   int sbi_create_enclave(struct enclave_create_param *param) {
       // 1. 参数有效性检查
       if (!param || !param->elf_ptr) {
           return -EINVAL;
       }
       
       // 2. 内存权限检查
       if (!is_valid_user_memory(param->elf_ptr, param->elf_size)) {
           return -EFAULT;
       }
       
       // 3. 资源限制检查
       if (param->mem_size > MAX_ENCLAVE_SIZE) {
           return -E2BIG;
       }
       
       // 4. 执行实际操作
       return create_enclave_impl(param);
   }

IOCTL安全接口
^^^^^^^^^^^^^

用户空间接口包含安全验证：

- 权限检查：验证调用者权限
- 参数验证：检查所有输入参数
- 资源限制：实施资源使用限制

证明机制
^^^^^^^^

远程证明
^^^^^^^^

Penglai支持远程证明机制：

1. **测量** ：计算飞地代码和数据的哈希值
2. **签名** ：使用硬件密钥对测量值签名
3. **验证** ：远程验证方验证证明

证明流程
^^^^^^^^

.. mermaid::

   sequenceDiagram
       participant V as 验证方
       participant H as 宿主
       participant E as 飞地
       participant SM as 安全监控器

       V->>H: 请求证明
       H->>SM: SBI_ATTEST_ENCLAVE
       SM->>SM: 计算测量值
       SM->>SM: 生成证明
       SM->>H: 返回证明
       H->>V: 发送证明
       V->>V: 验证证明

密钥管理
^^^^^^^^

密钥层次结构
^^^^^^^^^^^^

1. **根密钥** ：硬件内置的根信任密钥
2. **设备密钥** ：从根密钥派生的设备唯一密钥
3. **飞地密钥** ：从设备密钥派生的飞地特定密钥

密钥用途
^^^^^^^^

- **证明密钥** ：用于签名证明报告
- **加密密钥** ：用于数据加密和解密
- **完整性密钥** ：用于验证数据完整性

安全分析
^^^^^^^^

形式化验证
^^^^^^^^^^

安全属性的形式化表示：

.. code-block:: text

   // 机密性属性
   ∀ enclave E, memory M:
   E.memory ∩ host.accessible_memory = ∅

   // 完整性属性  
   ∀ enclave E, time t1, t2:
   t1 < t2 ∧ no_legitimate_write(E.memory, t1, t2) →
   E.memory(t1) = E.memory(t2)

安全审计
^^^^^^^^

定期安全审计包括：

1. **代码审查** ：静态代码分析
2. **漏洞扫描** ：自动化漏洞检测
3. **渗透测试** ：模拟攻击测试
4. **形式化验证** ：数学证明安全属性

结论
----

Penglai基于sPMP的安全模型为RISC-V平台上的敏感代码和数据提供了强大的隔离和保护。通过理解安全架构并遵循最佳实践，开发者可以构建既受益于硬件强制隔离又保持可用性的安全应用程序。

对于具体的安全问题或疑虑，请参阅Penglai文档或联系维护者。
