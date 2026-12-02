# Configure Server for LDAP and Kerberos

## Introduction

LDAP and Kerberos integration are configured in the Helm values of your Hopsworks installation.
This tutorial shows an administrator how to configure the application server for LDAP and Kerberos integration.

## Prerequisites

An accessible LDAP domain.
A Kerberos Key Distribution Center (KDC) running on the same domain as Hopsworks (Only for Kerberos).

### Step 1: Server Configuration for LDAP

Hopsworks uses the LDAP values below to configure the JNDI resource `ldap/LdapResource`, which communicates with your LDAP server to perform the authentication.

```yaml
hopsworks:
  payara:
    ldap:
      enabled: true
      jndilookupname: "dc=hopsworks,dc=ai"
      property:
        provider_url: "ldaps://ldap.hopsworks.ai:636"
        attributes_binary: "entryUUID"
        referral: "ignore"
        security:
          authentication: "simple"
          principal: "cn=hopsworks-lookup,ou=services,dc=hopsworks,dc=ai"
        additional_props:
          - key: "hopsworks\\.ldap\\.basedn"
            value: "dc=hopsworks,dc=ai"
```

- jndilookupname: should contain the LDAP domain, and so should the `hopsworks.ldap.basedn` entry of additional_props.
- provider_url: the address of the LDAP server.
  Use `ldaps://`, so the passwords Hopsworks sends to the server are encrypted.
- attributes_binary: is the binary unique identifier that will be used in subsequent logins to identify the user.
- security.authentication: how to authenticate to the LDAP server.
- security.principal: the user that will be used to query LDAP, a dedicated account that can only read the directory.
- referral: whether to follow or ignore an alternate location in which an LDAP Request may be processed.

Hopsworks reads the password of `security.principal` from the `credentials` key of the `ldap-credentials-secret` Secret.
The chart creates that Secret with a placeholder password, unless a Secret of that name already holds one.
To set the password, create the Secret before the install, or before the upgrade that turns LDAP on, and mark it as managed by the Hopsworks release:

```bash
kubectl create secret generic ldap-credentials-secret -n <namespace> --from-literal=credentials=<password>
kubectl label secret ldap-credentials-secret -n <namespace> app.kubernetes.io/managed-by=Helm
kubectl annotate secret ldap-credentials-secret -n <namespace> meta.helm.sh/release-name=<release> meta.helm.sh/release-namespace=<namespace>
```

Without the label and the annotations, Helm refuses to install over a Secret that it does not manage.
With `hopsworks.create_secrets: false` the chart does not create the Secret, so create it with the first command only.

### Step 2: Server Configuration for Kerberos

The Kerberos attributes are used to configure [SPNEGO](https://spnego.sourceforge.net/).
SPNEGO is used to establish a secure context between the requester and the application server when using Kerberos
authentication.

```yaml
hopsworks:
  payara:
    kerberos:
      enabled: true
      keyTabPrincipal: "HTTP/hopsworks.hopsworks.ai@HOPSWORKS.AI"
      keyTabSecretName: keytab-secret
      keyTabName: service.keytab
      krb5ConfigName: server-krb5-config
```

Both Kerberos and LDAP attributes need to be specified to configure Kerberos.
The LDAP attributes are explained above.

- keyTabPrincipal: the service principal, `HTTP/<host>@<REALM>`, where the host is the fully qualified name browsers use to reach Hopsworks.
- keyTabSecretName and keyTabName: the Secret that holds the service keytab, and its key in that Secret.
- krb5ConfigName: the ConfigMap that holds `krb5.conf`, from which SPNEGO reads the default realm and the location of the Kerberos KDC.

Create the keytab Secret and the `krb5.conf` ConfigMap before installing:

```bash
kubectl create secret generic keytab-secret -n <namespace> --from-file=service.keytab=<keytab file>
kubectl create configmap server-krb5-config -n <namespace> --from-file=krb5.conf=<krb5.conf file>
```
