飞地签名流程
=============

本文档解释了如何在蓬莱TEE（可信执行环境）系统中签署飞地。签署是一个 **关键的安全过程** ，确保只有授权代码可以在蓬莱飞地中运行，并能够在验证过程中验证飞地身份。

飞地签署是一个将 **加密签名** 附加到飞地二进制文件的过程。这个签名有两个关键用途：

1. **身份验证**：证明谁开发了飞地
2. **代码完整性**：确保飞地代码没有被篡改

在生产环境中，蓬莱的启动控制机制只允许来自授权开发者的已签署飞地执行。

蓬莱签署工具
-------------

蓬莱提供了一个专用的签署工具（ ``penglai_sign`` ），用于处理飞地签署过程。该工具支持多种签署模式，以适应不同的安全需求和操作环境。

特性
^^^^^

- 支持 **SM2加密算法** （中国国家加密标准）
- **多种签署模式** （单步和两步）
- 为飞地验证和白名单提取 **元数据**
- **验证** 签名

签署模式
---------

蓬莱支持两种签署方法，以适应不同的安全需求：

.. list-table::
   :widths: 15 35 25
   :header-rows: 1

   * - 签署模式
     - 描述
     - 适用于
   * - 单步
     - 整个签署过程在一个命令中完成
     - 开发、测试、简单工作流程
   * - 两步
     - 将哈希生成和签署分开，以更好地保护私钥
     - 生产环境、使用HSM的环境

飞地签署步骤指南
-----------------

前提条件
^^^^^^^^^

在签署之前，您需要：

1. 一个飞地二进制文件（ELF文件）
2. SM2私钥/公钥对

如果您没有SM2密钥对，可以使用OpenSSL 3.0生成一个：

.. code-block:: bash

    # 生成SM2椭圆曲线参数
    openssl genpkey -genparam -algorithm EC -out ecp.pem \
            -pkeyopt ec_paramgen_curve:sm2 \
            -pkeyopt ec_param_enc:named_curve
     
    # 使用SM2参数生成私钥
    openssl genpkey -paramfile ecp.pem -out SM2PrivateKey.pem

参考：`penglai_sign_tool.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai_sign_tool.md>`_

单步签署
^^^^^^^^^

这是最简单的方法，签署过程在一个命令中完成：

.. code-block:: bash

    ./penglai_sign sign -enclave your_enclave -key SM2PrivateKey.pem -out your_enclave-signed

该工具将：

1. 加载飞地二进制文件
2. 计算飞地哈希（度量值）
3. 使用您的私钥签署哈希
4. 更新飞地二进制文件以包含签名数据

参考：`sign_tool.c#L347-L383 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L347-L383>`_

两步签署
^^^^^^^^^

两步签署将哈希生成与签署过程分开，允许您将私钥保存在安全环境中：

1. **生成飞地哈希**：

   .. code-block:: bash

       ./penglai_sign gendata -enclave your_enclave -out metadata-file

2. **签署哈希**（可以在HSM等安全环境中完成）：

   .. code-block:: bash

       openssl pkeyutl -sign -in metadata-file -inkey SM2PrivateKey.pem -out sig-file \
           -rawin -digest sm3 -pkeyopt distid:someid

3. **验证签名**：

   .. code-block:: bash

       openssl pkeyutl -verify -in metadata-file -inkey SM2PrivateKey.pem -sigfile sig-file \
           -rawin -digest sm3 -pkeyopt distid:someid

4. **合并所有内容**：

   .. code-block:: bash

       ./penglai_sign catsig -enclave your_enclave -key SM2PublicKey.pem \
           -unsigned metadata-file -sig sig-file -out your_enclave-signed

参考：`sign_tool.c#L419-L462 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L419-L462>`_, `penglai_sign_tool.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai_sign_tool.md>`_

提取元数据
^^^^^^^^^^^

要从已签署的飞地中提取元数据进行验证或白名单：

.. code-block:: bash

    ./penglai_sign dump -enclave your_enclave-signed -dumpfile dump-file

这将提取包含飞地度量值、签名和公钥的160字节元数据。

参考：`sign_tool.c#L335-L346 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L335-L346>`_

理解签署过程
-------------

让我们探讨在签署飞地时幕后发生的情况：

.. mermaid::

    sequenceDiagram
        participant 用户
        participant 蓬莱签署工具
        participant 飞地二进制文件
        participant 密钥存储

        用户->>蓬莱签署工具: 运行签署命令
        蓬莱签署工具->>飞地二进制文件: 加载飞地二进制文件
        蓬莱签署工具->>蓬莱签署工具: 计算飞地哈希
        蓬莱签署工具->>密钥存储: 加载私钥
        蓬莱签署工具->>蓬莱签署工具: 使用私钥签署哈希
        蓬莱签署工具->>飞地二进制文件: 更新.note.penglaimeta段
        蓬莱签署工具->>用户: 返回已签署的飞地

步骤1：加载飞地
^^^^^^^^^^^^^^^^

签署工具首先加载飞地ELF文件，并准备进行度量值计算：

1. 计算飞地所需的内存
2. 将ELF段加载到虚拟内存
3. 定位存储签名数据的 ``.note.penglaimeta`` 段

参考：`sign_tool.c#L90-L121 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L90-L121>`_

步骤2：计算飞地哈希
^^^^^^^^^^^^^^^^^^^^

工具然后计算飞地的加密哈希（度量值），代表飞地的身份。这个哈希是从以下内容计算的：

- 飞地代码和数据段
- 内存布局信息
- 入口点和配置设置

这个哈希作为飞地的唯一标识符，并用于签署。

参考：`sign_tool.c#L32-L36 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L32-L36>`_

步骤3：签署哈希
^^^^^^^^^^^^^^^^

使用SM2私钥签署哈希，生成加密签名。这个签名证明飞地得到了私钥持有者的批准。

参考：`sign_tool.c#L369-L371 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L369-L371>`_

步骤4：更新ELF文件
^^^^^^^^^^^^^^^^^^^

最后，工具将以下信息添加到ELF文件的 ``.note.penglaimeta`` 段：

- 飞地哈希（32字节）
- 签名（64字节）
- 公钥（64字节）

这个160字节的结构（ ``enclave_css_t`` ）是蓬莱安全监视器在加载飞地时检查的，以验证飞地的真实性。

.. code-block:: c

    typedef struct _enclave_css_t {        /* 160字节 */
        unsigned char enclave_hash[HASH_SIZE];          /* (32) */
        unsigned char signature[SIGNATURE_SIZE];        /* (64) */
        unsigned char user_pub_key[PUBLIC_KEY_SIZE];    /* (64) */
    } enclave_css_t;

参考：`penglai_sign_tool.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai_sign_tool.md>`_

与验证的关系
-------------

飞地签署过程与远程验证密切相关：

1. 在飞地启动时，安全监视器计算飞地的 **度量值**

2. 这个度量值与 ``.note.penglaimeta`` 段中的已签署度量值进行比较

3. 对于远程验证，安全监视器生成一个 **报告** ，包含：

   - 飞地的度量值
   - 安全监视器对此度量值的签名

这允许远程方验证飞地的身份以及它是否在合法的蓬莱硬件上运行。

最佳实践
---------

1. **保护私钥**：将私钥安全存储，生产环境中最好使用硬件安全模块（HSM）
2. **生产环境使用两步签署**
3. **对飞地进行版本控制**：在飞地中包含版本信息，以便跟踪和管理不同版本
4. **分开开发和生产密钥**：使用不同的密钥进行开发和测试以及生产
5. **将飞地哈希加入白名单**：将批准的飞地哈希注册到蓬莱验证服务

故障排除
---------

您可能遇到的常见问题：

.. list-table::
   :widths: 50 50
   :header-rows: 1

   * - 问题
     - 可能的解决方案
   * - "ERROR: verify enclave_css struct failed!"
     - 确保您使用正确的密钥对进行签署和验证
   * - "ERROR: load enclave failed!"
     - 检查您的飞地二进制文件是否为有效的ELF文件
   * - "ERROR: UNSIGNED hash is wrong."
     - 确保哈希文件与正在签署的飞地匹配
   * - OpenSSL兼容性问题
     - 注意当前实现可能在OpenSSL和内部GM库之间有兼容性问题

结论
-----

飞地签署是蓬莱安全模型的基础部分，确保只有授权代码可以在TEE中执行。通过遵循本文档中概述的过程，您可以正确地为开发和生产环境签署飞地。
