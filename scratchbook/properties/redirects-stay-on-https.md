# redirects-stay-on-https

## Evidence
- `GET https://…/rabbit/5/` → `307 Location: http://api-production-d3790.up.railway.app/rabbit/5`.
- `GET https://…/rabbit-ui/` → `307 Location: http://…/rabbit-ui`.
- The `python-requests` client followed the redirect and got 200, so the key went out on the redirected request.

## If violated
The API key (and any future sensitive data) is sent unencrypted on the first hop.

## Instrumentation
This is likely a proxy-header trust issue between the edge and the app. That can't be confirmed black-box.

## Open questions
- Does the edge upgrade `http://` back to HTTPS? Not tested. Even if it does, the first hop is cleartext.
