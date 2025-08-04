API参考
========

本文档提供了Penglai SDK核心API的完整参考。

主机API
-------

主机API用于在非信任环境中管理飞地的生命周期。

PLenclave_init()
~~~~~~~~~~~~~~~~

初始化Penglai SDK环境。

.. code-block:: c

   int PLenclave_init();

**返回值**：
- 成功返回0
- 失败返回负错误码

PLenclave_create()
~~~~~~~~~~~~~~~~~~

创建新的飞地实例。

.. code-block:: c

   int PLenclave_create(enclave_t* enclave, enclave_args_t* args);

**参数**：
- ``enclave``：指向飞地结构的指针
- ``args``：飞地创建参数

**返回值**：
- 成功返回0
- 失败返回负错误码

PLenclave_run()
~~~~~~~~~~~~~~~

运行飞地。

.. code-block:: c

   int PLenclave_run(enclave_t* enclave);

PLenclave_destroy()
~~~~~~~~~~~~~~~~~~~

销毁飞地并清理资源。

.. code-block:: c

   int PLenclave_destroy(enclave_t* enclave);

飞地API
-------

飞地API在飞地内部使用，提供基本的运行时服务。

EAPP_RETURN()
~~~~~~~~~~~~~

从飞地返回到主机。

.. code-block:: c

   void EAPP_RETURN(long retval);

加密API
-------

Penglai SDK提供多种加密服务API。

AES加密
~~~~~~~

.. code-block:: c

   int aes_encrypt(void* plaintext, void* ciphertext, void* key, int len);
   int aes_decrypt(void* ciphertext, void* plaintext, void* key, int len);

SM2/SM3/SM4支持
~~~~~~~~~~~~~~~

支持中国国家密码标准：

.. code-block:: c

   int sm2_sign(void* message, void* signature, void* private_key);
   int sm3_hash(void* data, void* hash, int len);
   int sm4_encrypt(void* plaintext, void* ciphertext, void* key, int len);

.. seealso::
   
   - :doc:`crypto-services-overview_zh` - 加密服务详细说明
   - :doc:`sm2-sm3-sm4-support_zh` - 国密算法支持
