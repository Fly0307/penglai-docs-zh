证明机制 (Penglai-TVM)
==============================

Penglai支持本地证明(local attestation)，由主机和飞地(enclave)需要。监控器(Monitor)将返回证明报告，包括飞地和安全监控器的度量值。

前提条件
-------------
在使用本教程之前，请确保您已完成 :doc:`入门指南 <../Getting-started/intro_zh>`。

在当前版本中，我们使用ramfs作为根文件系统，因此需要预先将所有文件构建到ramfs中。
为简化此过程，我们定义了一个宏 ``SDK_FILES``，所有在 ``SDK_FILES`` 中定义的文件将在构建阶段添加到initramfs中。
当机器启动时，所有这些文件都存在于 **root** 目录中。

确保本教程中请求的所有文件都已添加到 ``SDK_FILES`` 中。

所需文件
>>>>>>>>>>>>>>>

::

  penglai.ko
  install.sh
  test-caller
  caller
  server
  server1

测试脚本
>>>>>>>>>>>>>

::

  sh install.sh
  ./test-caller caller server server1

在主机中获取证明报告
----------------------------------------

.. code-block:: c

  struct sm_report_t
  {
    unsigned char hash[HASH_SIZE];
    unsigned char signature[SIGNATURE_SIZE];
    unsigned char sm_pub_key[PUBLIC_KEY_SIZE];
  };

  struct enclave_report_t
  {
    unsigned char hash[HASH_SIZE];
    unsigned char signature[SIGNATURE_SIZE];
    uintptr_t nonce;
  };

  struct report_t
  {
    struct sm_report_t sm;
    struct enclave_report_t enclave;
    unsigned char dev_pub_key[PUBLIC_KEY_SIZE];
  };

  int PLenclave_attest(struct PLenclave *PLenclave, uintptr_t nonce);

 
主机可以调用 ``PLenclave_attest`` 函数获取飞地证明报告。证明报告由设备公钥、安全监控器报告和飞地报告组成。
主机可以通过证明报告验证合法的飞地。设备公钥和安全监控器公钥用于验证相应的签名。
证明过程中需要随机数(nonce)以确保其他人不能重用过时的证明报告。

在飞地中获取证明报告
-------------------------------------------

飞地可以获取自身和其他 :doc:`服务器飞地 <Tutorial-Penglai-TVM-server-enclave_zh>` 的证明报告，使用以下接口：

.. code-block:: c

  int get_report(char* name, struct report_t *report, unsigned long nonce);
  get_report(NULL, report, 1);
  get_report("server-enclave", report, 1);

飞地可以使用 ``get_report()`` 获取其证明报告。证明报告的结构与主机使用的报告相同。
如果被证明的飞地名称设置为NULL，它将返回当前飞地的证明报告，否则，它将返回给定服务器飞地名称的证明报告。
在调用服务器飞地之前，最好使用 ``get_report`` 验证服务器飞地的度量值。

远程证明可以基于本地证明实现。
