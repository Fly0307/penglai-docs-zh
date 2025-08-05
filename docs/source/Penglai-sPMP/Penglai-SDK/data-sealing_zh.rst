数据封存
========

数据封装是蓬莱飞地系统中的一个关键安全特性，它允许敏感数据在飞地内加密后再存储到飞地保护内存之外。本文档解释了数据封装的工作原理、其重要性以及如何在您的应用程序中使用它。

**数据封装** 是通过对数据进行加密保护的过程，以确保只有运行在特定平台上的特定飞地才能访问它。这使得敏感信息可以在飞地内存外安全存储，同时保留：

- **机密性**：封装的数据无法被未授权实体读取
- **完整性**：任何对封装数据的篡改都会被检测到
- **身份绑定**：数据只能由同一平台上的同一飞地解封

可以将数据封装想象为一个安全的保险箱，只能由创建它的特定飞地打开，且该飞地运行在同一物理机器上。

蓬莱中的数据封装工作原理
------------------------

蓬莱通过以下过程实现数据封装：

.. mermaid::

   sequenceDiagram
       participant 飞地应用程序
       participant 封装API
       participant 平台服务
       participant 外部存储

       飞地应用程序->>封装API: 调用 penglai_seal_data()
       封装API->>封装API: 生成随机盐和随机数
       封装API->>平台服务: 请求封装密钥 (EAPP_GET_KEY)
       平台服务->>封装API: 返回平台绑定密钥
       封装API->>封装API: 使用 SM4-OCB 加密数据
       封装API->>飞地应用程序: 返回封装数据结构
       飞地应用程序->>外部存储: 存储封装数据

       Note over 飞地应用程序,外部存储: 之后：解封过程

       飞地应用程序->>外部存储: 检索封装数据
       飞地应用程序->>封装API: 调用 penglai_unseal_data()
       封装API->>平台服务: 请求与存储盐相同的密钥
       平台服务->>封装API: 返回平台绑定密钥
       封装API->>封装API: 解密并验证数据
       封装API->>飞地应用程序: 如果验证通过，返回原始数据

封装数据结构包含解封所需的所有信息，包括：

- 加密随机数（初始化向量）
- 用于密钥派生的盐值
- 加密数据和附加验证数据的尺寸信息
- 加密数据本身及其验证标签

参考：`seal.h#L18-L24 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/seal.h#L18-L24>`_

在您的应用程序中使用数据封装
----------------------------

步骤 1：计算所需缓冲区大小
^^^^^^^^^^^^^^^^^^^^^^^^^^

在封装数据之前，您需要计算为封装数据结构分配多少内存：

.. code-block:: c

   uint32_t data_size = strlen((const char *)my_secret_data);
   uint32_t additional_size = strlen((const char *)additional_text);
   uint32_t sealed_size = penglai_calc_sealed_data_size(additional_size, data_size);
    
   // 检查溢出
   if (sealed_size == UINT32_MAX) {
       // 处理错误 - 数据太大
       return -1;
   }
    
   // 分配缓冲区
   uint8_t sealed_buffer[sealed_size];
   penglai_sealed_data_t *sealed_data = (penglai_sealed_data_t *)sealed_buffer;

参考：`seal_data.c#L48-L56 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/seal_data/seal_data.c#L48-L56>`_, `seal.h#L39 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/seal.h#L39>`_

步骤 2：封装您的数据
^^^^^^^^^^^^^^^^^^^^

调用封装函数并传入您的数据：

.. code-block:: c

   int ret = penglai_seal_data(
       additional_size,              // 附加验证数据的长度
       additional_text,              // 附加数据（如果大小为0，可以为NULL）
       data_size,                    // 要加密的数据长度
       my_secret_data,               // 要加密的数据
       sealed_size,                  // 分配的缓冲区大小
       sealed_data                   // 封装数据的输出缓冲区
   );
    
   if (ret != 0) {
       // 处理封装错误
       return -1;
   }
    
   // 现在 sealed_data 包含可以存储在飞地外的加密数据

参考：`seal_data.c#L58-L60 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/seal_data/seal_data.c#L58-L60>`_, `seal.h#L90-L95 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/seal.h#L90-L95>`_

步骤 3：存储封装数据
^^^^^^^^^^^^^^^^^^^^

封装数据现在可以安全地存储在飞地外，例如在常规内存、持久存储或传输到服务器。

步骤 4：在需要时解封数据
^^^^^^^^^^^^^^^^^^^^^^^^

当您需要再次访问数据时：

.. code-block:: c

   // 获取预期大小
   uint32_t decrypted_size = penglai_get_encrypt_txt_len(sealed_data);
   uint32_t additional_mac_size = penglai_get_add_mac_txt_len(sealed_data);
    
   // 分配缓冲区
   uint8_t decrypted_buffer[decrypted_size];
   uint8_t additional_mac_buffer[additional_mac_size];
    
   // 解封数据
   ret = penglai_unseal_data(
       sealed_data,                  // 封装数据结构
       additional_mac_buffer,        // 附加验证数据的缓冲区
       &additional_mac_size,         // 附加数据缓冲区的大小
       decrypted_buffer,             // 解密数据的缓冲区
       &decrypted_size               // 解密数据缓冲区的大小
   );
    
   if (ret != 0) {
       // 处理解封错误 - 数据可能被篡改
       return -1;
   }
    
   // 现在 decrypted_buffer 包含原始数据

参考：`seal_data.c#L69-L75 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/seal_data/seal_data.c#L69-L75>`_, `seal.h#L114-L118 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/seal.h#L114-L118>`_

技术细节
--------

封装数据结构
^^^^^^^^^^^^

封装数据存储在一个结构中，包括：

.. code-block:: c

   typedef struct _sealed_data_t {
       uint8_t nonce[SEAL_DATA_NONCE_LEN];     // 加密初始化向量
       uint8_t salt[SEAL_KEY_SALT_LEN];        // 密钥派生的盐
       uint32_t txt_encrypt_size;              // 加密文本的大小
       uint32_t add_mac_txt_size;              // 附加 MAC 文本的大小
       uint8_t payload_data[];                 // 数据存储的灵活数组
   } penglai_sealed_data_t;

``payload_data`` 数组按顺序包含以下元素：

1. 加密数据
2. 验证标签
3. 附加验证数据（可选）

参考：`seal.h#L18-L24 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/seal.h#L18-L24>`_

密码学实现
^^^^^^^^^^

蓬莱使用 SM4-OCB（中国加密标准）进行认证加密：

1. **密钥派生**：为每个飞地派生一个唯一的封装密钥，使用：

   - 随机盐（16字节）
   - 通过 ``EAPP_GET_KEY`` 系统调用获取的平台特定信息

2. **加密**：SM4-OCB 在一个操作中提供加密和认证：

   - 数据使用派生密钥和随机随机数进行加密
   - 生成一个覆盖加密数据和任何附加验证数据的验证标签

3. **内存清理**：所有敏感材料（密钥、盐、随机数）在使用后从内存中清除

参考：`seal.c#L137-L146 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/src/seal.c#L137-L146>`_, `seal.c#L151-L153 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/src/seal.c#L151-L153>`_

完整示例
--------

蓬莱 SDK 在 ``demo/seal_data`` 目录中包含一个完整示例：

.. code-block:: c

   // 要封装的数据
   uint8_t seal_data[] = "Data to encrypt, Hello penglai";
   uint8_t additional_text[] = "add mac text";
    
   // 计算所需缓冲区大小
   uint32_t data_len = strlen((const char *)seal_data);
   uint32_t add_len = strlen((const char *)additional_text);
   uint32_t sealed_data_len = penglai_calc_sealed_data_size(add_len, data_len);
   uint8_t sealed_data_buffer[sealed_data_len];
   penglai_sealed_data_t *sealed_data = (penglai_sealed_data_t *)sealed_data_buffer;
    
   // 封装数据
   ret = penglai_seal_data((const uint32_t)add_len, (const uint8_t *)additional_text,
               (const uint32_t)data_len, (const uint8_t *)seal_data,
               (const uint32_t)sealed_data_len, sealed_data);
    
   // 之后：解封数据
   uint32_t encrypt_add_len = penglai_get_add_mac_txt_len(sealed_data);
   uint32_t encrypt_data_len = penglai_get_encrypt_txt_len(sealed_data);
   uint8_t demac_data[encrypt_add_len];
   uint8_t decrypted_seal_data[encrypt_data_len];
    
   ret = penglai_unseal_data((const penglai_sealed_data_t *)sealed_data, demac_data,
               &encrypt_add_len, decrypted_seal_data, &encrypt_data_len);

参考：`seal_data.c#L6-L91 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/seal_data/seal_data.c#L6-L91>`_

关键考虑事项
------------

1. **平台绑定**：封装数据只能在与封装相同的物理平台上解封
2. **飞地身份**：在当前实现中，同一平台上的任何飞地都可以解封数据
3. **数据验证**：始终验证 ``penglai_unseal_data()`` 的返回值以确保数据完整性
4. **缓冲区大小**：确保为封装和解封操作分配足够的缓冲区空间

最佳实践
--------

1. **最小化封装数据**：仅封装需要保护的敏感数据
2. **处理错误**：始终检查返回值以检测篡改或损坏
3. **清理内存**：使用后清除内存中的敏感数据
4. **安全存储**：尽管封装数据受保护，但仍应实施适当的访问控制

API 参考
--------

.. list-table:: API 参考
   :header-rows: 1
   :widths: 40 60

   * - 函数
     - 描述
   * - ``penglai_calc_sealed_data_size()``
     - 计算封装数据所需缓冲区大小
   * - ``penglai_seal_data()``
     - 加密和认证数据
   * - ``penglai_unseal_data()``
     - 解密和验证封装数据
   * - ``penglai_get_add_mac_txt_len()``
     - 获取封装数据中附加 MAC 文本的大小
   * - ``penglai_get_encrypt_txt_len()``
     - 获取封装数据中加密文本的大小
   * - ``DeriveSealingKey()``
     - 内部函数，派生平台特定的封装密钥

有关详细参数信息，请参考头文件文档 ``lib/app/include/seal.h``。
