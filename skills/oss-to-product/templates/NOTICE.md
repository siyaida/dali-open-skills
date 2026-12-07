{{PRODUCT_NAME}}
Copyright (c) {{YEAR}} {{VENDOR_LEGAL_NAME}}

This product is built on {{UPSTREAM_NAME}} ({{UPSTREAM_URL}}).
Upstream commit: {{UPSTREAM_SHA}} ({{UPSTREAM_DATE}})
Upstream copyright: {{UPSTREAM_COPYRIGHT_LINES}}
Upstream licence: {{UPSTREAM_LICENCE}} - full text in LICENSE, unmodified.
{{#IF_PERMISSION}}
Commercial permission: {{AGREEMENT_REFERENCE}}, signed {{AGREEMENT_DATE}}, on file with {{VENDOR_LEGAL_NAME}}.
{{/IF_PERMISSION}}

Changes made by {{VENDOR_LEGAL_NAME}}:
- Product name, logo, colours, page titles, footer and contact details.
- Removal of upstream marketing pages and claims about the upstream's hosted service.
- Deployment configuration, documentation and install scripts.
- {{OTHER_CHANGES}}

Exceptions:
- {{OPEN_CORE_DIR}}/ is covered by {{OPEN_CORE_LICENCE}}, not by the licence above. Deployments
  of {{PRODUCT_NAME}} do not run this code in production. Mechanism: {{NON_INVOCATION_MECHANISM}}.
  See {{OPEN_CORE_DIR}}/VENDOR-NOTE.md.

Source code:
- {{SOURCE_OFFER}}  (for AGPL engines: the "Source" link shown in the running application)

{{UPSTREAM_NAME}} and its logo are trademarks of their owner. {{PRODUCT_NAME}} is not endorsed by
or affiliated with the upstream project.
