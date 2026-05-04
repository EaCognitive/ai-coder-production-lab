# Offline License Activation

Offline activation applies when the affected workstation cannot reach the license service. Support must verify the product, product version, license type, and whether the machine is online before proposing remediation.

For offline seats, generate the request file on the affected workstation, move it to an online machine, complete activation in the license portal, and return the response file to the workstation. Do not ask a customer to reveal a license key in a support ticket. Do not print or log raw license secrets.

If WSCAD-510 appears during activation on an offline workstation, use the offline activation path. Confirm the license type, create the request file, complete activation from an online machine, and import the response file on the affected workstation.

If the ticket does not include the license type or online/offline status, ask for those details before recommending activation steps.

# License Blocking Work

A license failure that prevents application startup or blocks many users should be treated as high priority. If the machine is offline, use the offline activation path and collect the exact error message before escalation.
