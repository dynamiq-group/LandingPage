// Generated from sitekit/refused.py by `python -m sitekit.export_ts`. Do not edit —
// regenerate with `make site-contracts` at the repo root.
//
// The refused-target rules (spec §4.6.8), the same sources lint applies to
// adapter.json. Names and labels are matched by whole word on `words(text)`;
// paths by whole segment on `normalisePath(url)`.

// The sources are written so JS reads them as Python `re` does; WORD splits
// camelCase, snake_case and kebab-case. The label and name patterns run on
// `words()`; the path patterns on `normalisePath()`, ADD_TO_CART_QUERY,
// CART_CHANGE_QUERY and COMMIT_QUERY on the query. Adding to the cart is refused
// outside an add_to_cart tool only; a commit (COMMIT_LABEL on a button or link,
// COMMIT_PATH, COMMIT_QUERY) is refused everywhere. PRIVATE_PATH and
// PRIVATE_QUERY mark the visitor's own pages (isPrivatePath), which are looked
// at, not committed. Both read a route-like fragment (FRAGMENT_ROUTE: #/…,
// #!/… or #!…) as a URL too.
export const WORD = /* @__PURE__ */ new RegExp("[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+", "g");
export const COMBINING_MARK = /* @__PURE__ */ new RegExp("[\u0300-\u036f]", "g");
export const SECRET_NAME = /* @__PURE__ */ new RegExp("\\b(?:^card$|card ?(?:number|num|no|holder|details|expiry|cvv|cvc|code|pin)|(?:credit|debit) ?cards?|cc ?(?:number|num|no|csc|cvv|cvc|exp[a-z]*|name)|cvv|cvc|csc|expiry|expiration|exp ?date|iban|ifsc|ssn|social ?security|account ?(?:number|num|no)|otp|one ?time ?(?:code|password|pin)|verification ?code|security ?code|pass ?code|passw(?:or)?d|pwd|m?pin(?! ?codes?\\b)|^upi$|upi ?(?:id|pin|vpa)|aadhaa?r|^pan$|pan ?(?:number|card|no))\\b", "i");
export const NATIONAL_ID = /* @__PURE__ */ new RegExp("\\b(?:rut|^run$|cedula|dni|^nie$|nif|cpf|curp|national ?id)\\b", "i");
export const PAYMENT_LABEL = /* @__PURE__ */ new RegExp("\\b(?:place (?:(?:an|my|your|the) )?order|^(?:[0-9]+ |btn |button )?pay\\b|pay ?now|buy (?:it )?now|^buy$|^purchase(?: now)?$|order now|^donate(?: now)?$|complete (?:(?:my|your|the) )?(?:order|purchase|payment)|confirm (?:(?:my|your|the) )?(?:order|payment|purchase)|submit (?:(?:my|your|the) )?(?:order|payment)|make (?:a )?payment|(?:proceed|continue|go) to (?:pay(?:ment)?|checkout)|checkouts?|check out(?: now| securely)?(?: [0-9]+)*$|check out (?:btn|button|link|cta)|payment ?(?:button|request)|pay ?pal|apple ?pay|google ?(?:pay|wallet)|g ?pay|shop ?pay(?! installments)|amazon ?pay|samsung ?pay|paytm|phone ?pe|venmo|klarna|after ?pay)\\b", "i");
export const ACCOUNT_LABEL = /* @__PURE__ */ new RegExp("\\b(?:log ?out|sign ?(?:out|off)|(?:delete|close|deactivate|remove) (?:(?:my|your|the) )?account|cancel (?:(?:my|your|the) )?(?:subscription|membership)|unsubscribe)\\b", "i");
export const REFUSED_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:checkouts?|order-pay)(?:\\.[a-z0-9]+)?(?![^/;])|^/?(?:pay|payments?)(?:\\.[a-z0-9]+)?(?![^/;])|/(?!(?:pages|policies)/)[^/;]+/(?:pay|payments?)(?:\\.[a-z0-9]+)?(?![^/;])|(?:^|/)cart/[0-9]+:[0-9]+|(?:^|/)(?:(?:[a-z0-9]+-)*log[-_]?out|sign[-_]?out|(?:delete|close|deactivate|remove)[-_]?(?:my[-_]?)?account)(?:\\.[a-z0-9]+)?(?![^/;])|(?:^|/)account/(?:delete|close|deactivate|login)(?:\\.[a-z0-9]+)?(?![^/;])|(?:^|/)cart/clear(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const CART_ADD_PATH = /* @__PURE__ */ new RegExp("(?:^|/)cart/add(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const ADD_TO_CART_QUERY = /* @__PURE__ */ new RegExp("add-to-cart=", "i");
export const CART_CHANGE_QUERY = /* @__PURE__ */ new RegExp("(?:^|[&;])[ +]*(?:undo[ +._\\[]item|order[ +._\\[]again)(?:\\[[^&;=]*)?=", "i");
export const CART_CLEAR_QUERY = /* @__PURE__ */ new RegExp("(?:^|[&;])[ +]*(?:empty|clear)[-_ +.\\[]?(?:cart|basket)(?:\\[[^&;=]*)?(?![^=&;])", "i");
export const CART_EDIT_PATH = /* @__PURE__ */ new RegExp("(?:^|/)cart/change(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const CART_EDIT_QUERY = /* @__PURE__ */ new RegExp("(?:^|[&;])[ +]*remove[ +._\\[]item(?:\\[[^&;=]*)?=", "i");
export const CART_UPDATE_PATH = /* @__PURE__ */ new RegExp("(?:^|/)cart/update(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const CART_CLEAR_LABEL = /* @__PURE__ */ new RegExp("\\b(?:(?:empty|clear) (?:the |my |your )?(?:shopping )?(?:cart|bag|basket)|^remove all(?: items| products)?(?: from (?:the |my |your )?(?:cart|bag|basket))?$)\\b", "i");
export const CART_PATH = /* @__PURE__ */ new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}cart(?:/(?:change|update))?(?:\\.[a-z0-9]+)?/?(?![^;])", "i");
export const CHECKOUT_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:checkouts?|order-pay)(?:\\.[a-z0-9]+)?(?![^/;])|^/?(?:pay|payments?)(?:\\.[a-z0-9]+)?(?![^/;])|/(?!(?:pages|policies)/)[^/;]+/(?:pay|payments?)(?:\\.[a-z0-9]+)?(?![^/;])|(?:^|/)cart/[0-9]+:[0-9]+", "i");
export const LOCALIZATION_PATH = /* @__PURE__ */ new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}localization/?(?![^;])", "i");
export const CONSENT_LABEL = /* @__PURE__ */ new RegExp("\\b(?:i ?(?:agree|accept|consent|understand|have read|confirm)|agree|consent|terms(?: and| of)?(?: conditions| service| use| sale)?|privacy ?(?:policy|notice)|opt ?in|gdpr|accepts? marketing|marketing|newsletter|subscribe|(?:email|text|sms|whats ?app|send|notify|contact|call) me|news and offers|offers|promotions?|promotional|deals|updates|news|partners|third part(?:y|ies)|share my (?:details|data)|communications?|keep me (?:posted|updated|informed|in the loop)|(?:ich )?m(?:o|oe)chte\\b.*\\b(?:angebote|newsletter|informiert)|angebote|werbung|einwillig\\w*|datenschutz\\w*|ofertas|promociones|novedades|acepto|offres|j accepte|offerte|accetto|aanbiedingen)\\b", "i");
export const SECRET_AUTOCOMPLETE = /* @__PURE__ */ new RegExp("(?:^|[ \\t\\n\\r\\f])(?:cc-[^ \\t\\n\\r\\f]*|[^ \\t\\n\\r\\f]*password|one-time-code)(?![^ \\t\\n\\r\\f])", "i");
export const SECRET_FIELD = /* @__PURE__ */ new RegExp("\\b(?:exp(?:iry|iration|ires)? ?(?:month|year|mm|yy|yyyy)|mm ?yy(?:yy)?|valid ?(?:thru|through|till|until)|name on (?:the )?card|card ?holder|vpa|2 ?fa|mfa|tfa|totp|(?:auth(?:entication)?|authenticator|login|sign ?in|sms|access) ?codes?|(?:[0-9]+ )?digits? code|code (?:we |that we )?(?:sent|texted|emailed|messaged)|acct ?(?:no|num|number)?|bank ?(?:account|acc|acct)|routing ?(?:number|num|no)|sort ?code|pswd|passwd|^pass$|(?:new|old|current|confirm|re) ?pass)\\b", "i");
export const ADD_TO_CART_LABEL = /* @__PURE__ */ new RegExp("\\b(?:add (?:it |this |item |items )?to (?:the |my |your |shopping )?(?:cart|bag|basket)|add ?(?:to|2)? ?cart|product form submit|product submit button)\\b", "i");
export const COMMIT_LABEL = /* @__PURE__ */ new RegExp("\\b(?:book ?now|book (?:(?:an|a|my|your|the) )?appointments?|confirm (?:(?:my|your|the) )?(?:booking|appointment|reservation|subscription|order|payment)|submit|send (?:(?:a|us a|my|your|the) )?(?:message|application|request|enquiry|inquiry)|apply ?now|register|sign ?up|subscribe(?! (?:and )?save\\b)|unsubscribe|rsvp|vote|donate|cancel (?:(?:my|your|the) )?(?:appointment|booking|reservation|subscription|order|membership)|delete|remove (?:(?:my|your|the) )?(?:account|subscription)|reserve ?now|reserve (?:(?:a|my|your|the) )?(?:table|room|seat|spot|slot)|schedule (?:(?:a|an|my|your|the) )?(?:call|appointment|visit|tour|demo|consultation)|request (?:(?:a|my|your|the) )?(?:call ?back|(?:free )?quote|demo)|get (?:(?:a|your|the) )?(?:free )?quote|(?:en|in)quire now|book (?:(?:a|an|my|your|the) )?(?:demo|table|call|consultation|tour)|log ?in|sign ?in|create (?:(?:a|an|my|your) )?(?:new )?account|(?:post|write|submit|leave) (?:(?:a|my|your) )?review|report (?:(?:a|an|this) )?(?:problem|issue|abuse|bug|error)|(?:order|buy) again|^reserve$|senden|absenden|abschicken|enviar|envoyer|invia|verzenden|buchen|reservieren|reservar|reserver|prenota|bestellen|kaufen|comprar(?! por\\b)|acheter(?! par\\b)|registrieren|einloggen|iniciar sesion|connexion|s inscrire)\\b", "i");
export const COMMIT_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:unsubscribe|cancel|rsvp|vote|delete|opt[-_]?out|(?:cancel|delete|unsubscribe)[-_](?:subscription|appointment|booking|reservation|order|membership|all)|(?:delete|set[-_]default)[-_]payment[-_]method)(?:\\.[a-z0-9]+)?(?![^/;])|^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}discount/[^/;]", "i");
export const COMMIT_QUERY = /* @__PURE__ */ new RegExp("(?:^|[&;])[ +]*(?:action(?:\\[[^&;=]*)?=[ +]*(?:delete|cancel|unsubscribe)[ +]*(?![^&;])|cancel[ +._\\[]order(?:\\[[^&;=]*)?=|discount(?:\\[[^&;=]*)?=)", "i");
export const PRIVATE_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:account|my[-_]?account)(?:\\.[a-z0-9]+)?(?![^/;])|^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}(?:profile|addresses|wishlist|user/settings)(?:\\.[a-z0-9]+)?(?![^/;])|^/?[0-9]+/orders/[a-z0-9]{16,}(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const PRIVATE_QUERY = /* @__PURE__ */ new RegExp("(?:^|[&;])[ +]*(?:route(?:\\[[^&;=]*)?=[ +]*account(?:/[^&;]*)?|controller(?:\\[[^&;=]*)?=[ +]*(?:my-account|identity|addresses|history|order-detail)|page(?:\\[[^&;=]*)?=[ +]*account)[ +]*(?![^&;])", "i");
export const FRAGMENT_ROUTE = /* @__PURE__ */ new RegExp("^(?:!|%21)?(?=(/|\\\\|%2f|%5c))|^(?:!|%21)", "i");
export const ORIGIN = /* @__PURE__ */ new RegExp("^(?:[a-z][a-z0-9+.\\-]*:/*|/{2,})[^/]*", "i");
export const NUL = /* @__PURE__ */ new RegExp("%(?:25)*00|%u0000|%c0%80|\\x00", "gi");
export const URL_NOISE = /* @__PURE__ */ new RegExp("[\\t\\n\\r]", "g");
export const SEGMENT_TRAIL = /* @__PURE__ */ new RegExp("[. ]+(?=[/;]|$)", "g");
export const CONSENT_CHOICE_LABEL = /* @__PURE__ */ new RegExp("\\b(?:(?:accept|allow|reject) (?:all(?: cookies)?|cookies)|cookies? (?:settings|preferences)|i (?:agree|accept)|manage (?:consent|cookies)|^(?:accept|agree)$|(?:alle )?akzeptieren|alle ablehnen|(?:tout )?accepter|tout refuser|aceptar(?: todo| todas)?|rechazar(?: todo)?|accett(?:a|are)(?: tutto)?|rifiuta(?: tutto)?|alles accepteren|^(?:ok )?got it$)\\b", "i");
export const OPT_IN_LABEL = /* @__PURE__ */ new RegExp("\\b(?:newsletters?|sign me up|notify me (?:by|via|on) (?:e ?mail|sms|text|whats ?app)|join (?:now|us|(?:the|our) (?:list|club|community|wait ?list|newsletter|mailing list))|follow (?:us|this (?:brand|store|shop|seller))|abonnieren|anmelden|suscrib(?:ir(?:se)?|ete)|s abonner|abbonati|iscriviti|inschrijven)\\b", "i");
export const OPT_IN_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:[a-z0-9]+[-_])*(?:newsletters?|subscribe|subscriptions?|opt[-_]?ins?)(?:[-_][a-z0-9]+)*(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const FORM_SEND_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:[a-z0-9]+[-_])*(?:contact|reviews?|votes?|call[-_]?backs?|quotes?|enquir(?:y|ies)|inquir(?:y|ies))(?:[-_][a-z0-9]+)*(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const STATE_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:(?:[a-z0-9]+-)*log[-_]?out|sign[-_]?out|(?:delete|close|deactivate|remove)[-_]?(?:my[-_]?)?account)(?:\\.[a-z0-9]+)?(?![^/;])|(?:^|/)account/(?:delete|close|deactivate|login)(?:\\.[a-z0-9]+)?(?![^/;])|(?:^|/)cart/clear(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const CREDENTIAL_KEY = /* @__PURE__ */ new RegExp("\\b(?:passw(?:or)?d|pwd|passwd|pswd|otp|one ?time ?(?:code|password|pin)|cvv|cvc|csc|card ?(?:number|num|no|cvv|cvc)|cc ?(?:number|num|no|cvv|cvc|csc)|m ?pin|upi ?pin)\\b", "i");
export const PAYMENT_HOST = /* @__PURE__ */ new RegExp("(?:^|\\.)(?:razorpay\\.com|rzp\\.io|stripe\\.com|stripe\\.network|paypal\\.com|braintreegateway\\.com|payu\\.in|payu\\.com|payumoney\\.com|cashfree\\.com|juspay\\.in|paytm\\.(?:com|in)|phonepe\\.com|ccavenue\\.com|billdesk\\.com|adyen\\.com|checkout\\.com|klarna\\.com|afterpay\\.com|simpl\\.in|getsimpl\\.com|pay\\.shopify\\.com|checkout\\.shopify\\.com|shop\\.app|pay\\.google\\.com|apple-pay-gateway(?:-[a-z0-9-]+)?\\.apple\\.com|mollie\\.com|squareup\\.com|instamojo\\.com|easebuzz\\.in|pay\\.amazon\\.(?:in|com)|payments\\.amazon\\.(?:in|com)|amazonpay\\.(?:in|com)|pay-api\\.amazon\\.[a-z.]+|paddle\\.com|authorize\\.net|worldpay\\.com|mobikwik\\.com|snapmint\\.com|lazypay\\.in|zestmoney\\.in|payglocal\\.in|pinelabs\\.com|sezzle\\.com|affirm\\.com|2checkout\\.com|bluesnap\\.com|eway\\.com\\.au|mercadopago\\.com|xendit\\.co|midtrans\\.com|paystack\\.co|flutterwave\\.com)(?::[0-9]+)?$", "i");
export const PAYMENT_TELEMETRY = /* @__PURE__ */ new RegExp("^(?:(?:m|r|q)\\.stripe\\.com|lumberjack[a-z0-9.-]*\\.razorpay\\.com)(?::[0-9]+)?/|^(?:www\\.)?paypal\\.com(?::[0-9]+)?/xoplatform/logger/", "i");
export const TRACKER_ENDPOINT = /* @__PURE__ */ new RegExp("^(?:(?:www|web|m)\\.)?facebook\\.com(?::[0-9]+)?/tr/?$|^(?:[a-z0-9-]+\\.)*(?:connect\\.facebook\\.net|google-analytics\\.com|analytics\\.google\\.com|googletagmanager\\.com|doubleclick\\.net|googleadservices\\.com|googlesyndication\\.com|track\\.hubspot\\.com|hs-analytics\\.net|hs-banner\\.com|hsadspixel\\.net|hs-scripts\\.com|evergage\\.com|evgnet\\.com|igodigital\\.com|cquotient\\.com|c360a\\.salesforce\\.com|hotjar\\.com|hotjar\\.io|clarity\\.ms|bat\\.bing\\.com|analytics\\.tiktok\\.com|ct\\.pinterest\\.com|px\\.ads\\.linkedin\\.com|snap\\.licdn\\.com|tr\\.snapchat\\.com|analytics\\.twitter\\.com|static\\.ads-twitter\\.com|api\\.segment\\.io|cdn\\.segment\\.com|api(?:-[a-z0-9]+)?\\.mixpanel\\.com|api(?:2|-[a-z0-9]+)?\\.amplitude\\.com|heapanalytics\\.com|fullstory\\.com|mc\\.yandex\\.(?:ru|com))(?::[0-9]+)?/|^(?:www\\.)?google\\.com(?:\\.[a-z]{2})?(?::[0-9]+)?/(?:ccm|rmkt)/collect/?$", "i");
export const PERSONAL_VALUE = /* @__PURE__ */ new RegExp("[a-z0-9._%+-]+@[a-z0-9-]+(?:\\.[a-z0-9-]+)*\\.[a-z]{2,}|^[+ ](?:[ ()./-]*[0-9]){10,15}$", "i");
export const OPT_IN_GET_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:[a-z0-9]+[-_])*(?:newsletters?|subscribe|opt[-_]?ins?)(?:[-_][a-z0-9]+)*(?:\\.(?!(?:m?js|css|png|jpe?g|gif|svg|webp|avif|ico|woff2?|ttf|map)(?![a-z0-9]))[a-z0-9]+)?(?![^/;])", "i");
export const SHOP_BACKEND_HOST = /* @__PURE__ */ new RegExp("(?:^|\\.)(?:myshopify\\.com|commercetools\\.com|mybigcommerce\\.com|api\\.bigcommerce\\.com|saleor\\.cloud|swell\\.store)(?::[0-9]+)?$", "i");
export const ACCOUNT_POST_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:me|customers?|users?|addresse?s?|address[-_]?book|profiles?|accounts?)(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const ORDER_ACT_WORDS = /* @__PURE__ */ new RegExp("\\b(?:(?:place|create|submit|confirm|complete) ?orders?|orders? (?:create|place|submit|confirm|complete)|purchases?|buy ?now)\\b", "i");
export const CONSENT_ACT_WORDS = /* @__PURE__ */ new RegExp("\\b(?:[a-z]*consents?[a-z]*|cookies?|gdpr|ccpa|privacy ?(?:choices?|preferences?|settings))\\b", "i");
export const FORM_SEND_GET_WORDS = /* @__PURE__ */ new RegExp("\\b(?:(?:contact|enquir(?:y|ies)|inquir(?:y|ies)|messages?|leads?|reviews?|quotes?|call ?backs?|callbacks?|forms?|feedback) (?:[a-z]+ )?(?:submit|send|post|create|save|add)|(?:submit|send|post|create|save|add) (?:[a-z]+ )?(?:contact|enquir(?:y|ies)|inquir(?:y|ies)|messages?|leads?|reviews?|quotes?|call ?backs?|callbacks?|forms?|feedback)|form ?responses?)\\b", "i");
export const APP_PROXY_PATH = /* @__PURE__ */ new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}apps/[^/;]+(?:/|$)", "i");
export const TELEMETRY_PATH = /* @__PURE__ */ new RegExp("^(?!(?:[^?#]*/)?(?:carts?|checkouts?|accounts?|discounts?|localization|orders?|payments?|contact|forms?|login|register|subscribe|newsletter)(?:[/._-]|$))/?(?:\\.well-known/|(?:[^?#]*/)?(?:analytics|telemetry|collect|beacon|pixel|metrics|rum|insights|produce|produce_batch|monorail)(?:\\.[a-z0-9]{1,5})?(?:/|$))", "i");
export const SUBMIT_NEVER_LABEL = /* @__PURE__ */ new RegExp("\\b(?:book(?:ing)?|reserve|reservation|register|registration|sign ?(?:in|up|on)|log ?in|create (?:an |my |your )?account|subscribe|unsubscribe|cancel|delete|remove|rsvp|donate|schedule|confirm (?:(?:my|your|the) )?(?:booking|appointment|reservation|order|subscription))\\b", "i");
export const SUBMIT_FORM_KIND = /* @__PURE__ */ new RegExp("^(?:customer|create customer|customer login|customer address|recover customer password|reset customer password|activate customer password|guest login|storefront password|product|cart|localization)$|\\b(?:newsletters?|subscribe|subscription|sign ?(?:up|in)|log ?in|register|registration|checkout)\\b", "i");
export const NEVER_POST_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:orders?|auth|oauth2?|confirm|confirmation|bookings?|reservations?|appointments?|(?:[a-z0-9]+[-_:])*(?:log[-_]?in|sign[-_]?(?:in|on|up)|register|registration|consents?))(?:[-_][a-z0-9]+)*(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const THIRD_PARTY_ORDER_PATH = /* @__PURE__ */ new RegExp("(?:^|/)(?:[a-z0-9]+[-_])*(?:checkouts?|orders?|place[-_]?orders?|payments?)(?:[-_][a-z0-9]+)*(?:\\.[a-z0-9]+)?(?![^/;])", "i");
export const ACTION_NEVER = /* @__PURE__ */ new RegExp("^(?:[a-z0-9]+[-_])*(?:checkouts?|place[-_]?orders?|orders?|pay|payments?|log[-_]?in|sign[-_]?(?:in|up|on)|register|registration|newsletters?|subscribe|consents?)(?:[-_][a-z0-9]+)*$|^(?:checkout|customer|order|payment|cart[a-z0-9]*complet)[a-z0-9]*$", "i");
export const CONSENT_RECEIPT = /* @__PURE__ */ new RegExp("^(?:[a-z0-9-]+\\.)*cookiebot\\.(?:com|eu)(?::[0-9]+)?/logconsent|^(?:[a-z0-9-]+\\.)*(?:onetrust\\.(?:com|io)|cookielaw\\.org)(?::[0-9]+)?/(?:[^?#]*/)?consent-?receipts?(?![a-z])|^(?:[a-z0-9-]+\\.)*usercentrics\\.(?:eu|com)(?::[0-9]+)?/(?:[^?#]*/)?consents?(?![a-z])|^(?:[a-z0-9-]+\\.)*(?:privacy-center\\.org|didomi\\.io)(?::[0-9]+)?/(?:[^?#]*/)?consents?(?![a-z])|^(?:[a-z0-9-]+\\.)*iubenda\\.com(?::[0-9]+)?/(?:[^?#]*/)?cons(?:ent)?s?(?![a-z])|^(?:[a-z0-9-]+\\.)*(?:consensu\\.org|cmp\\.quantcast\\.com|choice\\.quantcast\\.com)(?::[0-9]+)?/|^(?:[a-z0-9-]+\\.)*(?:cookieyes\\.com|osano\\.com|termly\\.io|trustarc\\.com|axeptio\\.(?:eu|com))(?::[0-9]+)?/(?:[^?#]*/)?(?:log|record|consents?|receipts?)(?![a-z])|/consent/[^/?#]+/receipts?(?![a-z])", "i");
export const OPT_IN_BOX_LABEL = /* @__PURE__ */ new RegExp("\\b(?:marketing|newsletters?|offers|promotions?|promotional|deals|updates|news|subscribe|opt ?in|(?:email|text|sms|whats ?app|send|notify) me|keep me (?:posted|updated|informed|in the loop)|partners|third part(?:y|ies)|share my (?:details|data)|communications?|angebote|werbung|newsletter|ofertas|promociones|novedades|offres|offerte|aanbiedingen)\\b", "i");
export const POSTAL_FIELD = /* @__PURE__ */ new RegExp("\\b(?:pin ?codes?|post ?codes?|postal(?: ?codes?)?|zip(?: ?codes?)?|plz|cep)\\b", "i");
export const EMAIL_FIELD = /* @__PURE__ */ new RegExp("\\b(?:e ?mail|mail|correo|courriel)\\b", "i");
export const NAME_FIELD = /* @__PURE__ */ new RegExp("\\b(?:(?:first|last|full|given|family|middle|sur|your|contact|customer|user) ?name|f ?name|l ?name|nombres?|apellidos?|nome|sobrenome|nom|prenom|vorname|nachname|naam|achternaam)\\b", "i");
export const LINE_ITEM_PROPERTY = /* @__PURE__ */ new RegExp("^ *(?:properties|attributes)\\[", "i");
export const ADDRESS_FIELD = /* @__PURE__ */ new RegExp("\\b(?:street|address(?: ?line)?(?: ?[0-9])?|addr|direccion|endereco|adresse|strasse)\\b", "i");
export const TEL_FIELD = /* @__PURE__ */ new RegExp("\\b(?:tel|telephone|phone|cell|whats ?app|telefono|telefone|telefon|movil|celular|(?:mobile|handy) ?(?:numbers?|num|no|nr|nummer|numero|phone|tel))\\b", "i");
export const FILTER_CODE_NAME = /* @__PURE__ */ new RegExp("\\b(?:filters?|facets?|sort|sorting|sortby|prices?|ranges?|min|max|gte|lte|qty|quantity|pages?|search|query)\\b", "i");
export const STRONG_CODE_NAME = /* @__PURE__ */ new RegExp("\\b(?:e ?mail|correo|courriel|pass ?word|passwort|contrasena|mot de passe|tel|telephone|phone|telefon\\w*|telefone|address(?: ?line)?|addr|adresse|street|strasse|direccion|endereco)\\b", "i");
export const MOBILE_CODE_NAME = /* @__PURE__ */ new RegExp("^(?:mobile|handy)$", "i");
export const MOBILE_WORD = /* @__PURE__ */ new RegExp("\\b(?:mobile|handy)\\b", "i");
export const CONSENT_CONTAINER_NAME = /* @__PURE__ */ new RegExp("cookie|consent|gdpr|privacy", "i");
export const CUSTOMER_ATTR = /* @__PURE__ */ new RegExp("customer", "i");
export const EMAIL_LABEL = /* @__PURE__ */ new RegExp("\\b(?:e ?mail|correo|courriel|mail address)\\b", "i");
export const TEL_LABEL = /* @__PURE__ */ new RegExp("\\b(?:phone|telefon\\w*|telephone|whats ?app|(?:mobile|handy) ?(?:numbers?|no|nr|nummer|numero|phone|tel)|(?:numbers?|nummer|numero)(?: (?:de|du|of|del|di|vom))? (?:mobile|handy))\\b", "i");
export const NAME_LABEL = /* @__PURE__ */ new RegExp("\\b(?:full name|first name|last name|vorname|nachname|nombre|apellidos?|prenom|nom de famille|cognome|^(?:your )?name$)\\b", "i");
export const ADDRESS_LABEL = /* @__PURE__ */ new RegExp("\\b(?:address|adresse|direccion|indirizzo)\\b", "i");
export const PASSWORD_LABEL = /* @__PURE__ */ new RegExp("\\b(?:password|passwort|contrasena|mot de passe)\\b", "i");

/** What counts as a form control for SECRET_NAME, with FORM_CONTROL_ROLES. */
export const FORM_CONTROL_SELECTOR = "input, textarea, select, [contenteditable]";
export const FORM_CONTROL_ROLES: readonly string[] = ["checkbox", "combobox", "listbox", "radio", "searchbox", "slider", "spinbutton", "switch", "textbox"];

/** Lower-case words joined by one space: "PayPal" → "pay pal" (NFKD first, its
 * combining accents dropped: "Möchte" → "mochte"). Anything but a string is no
 * words: a page can hand the executor an element where it reads a name (DOM
 * clobbering: a form's <input name="id"> is its form.id). */
export function words(text: string): string {
  if (typeof text !== "string") return "";
  const folded = text.normalize("NFKD").replace(COMBINING_MARK, "");
  return (folded.match(WORD) ?? []).join(" ").toLowerCase();
}

/** A form control's name, id or aria-label that marks a secret (card, OTP, PIN…). */
export function isSecretName(name: string): boolean {
  return SECRET_NAME.test(words(name));
}

/** A field naming a national identity number: secret to type, yet no login. */
export function isNationalId(name: string): boolean {
  return NATIONAL_ID.test(words(name));
}

/** A button or link label that pays, orders or checks out. */
export function isPaymentLabel(label: string): boolean {
  return PAYMENT_LABEL.test(words(label));
}

/** A button or link label that logs out, deletes the account or unsubscribes. */
export function isAccountLabel(label: string): boolean {
  return ACCOUNT_LABEL.test(words(label));
}

function decodeOnce(text: string): string {
  return text.replace(/%([0-9A-Fa-f]{2})/g, (_m: string, hex: string) =>
    String.fromCharCode(parseInt(hex, 16)),
  );
}

/** `text` without NULs or URL noise (tab, CR, LF). */
function clean(text: string): string {
  return text.replace(NUL, "").replace(URL_NOISE, "");
}

/** `url` up to its query or fragment, NULs, tabs and newlines dropped, each
 * %XX decoded once, \ made /, trailing dots and spaces cut from each
 * segment, runs of / made one. */
export function normalisePath(url: string): string {
  return tidy(decodedPath(url));
}

function decodedPath(url: string): string {
  const path = url.split(/[?#]/, 1)[0] ?? "";
  return clean(decodeOnce(clean(path))).replace(/\\/g, "/");
}

function tidy(path: string): string {
  return path.replace(SEGMENT_TRAIL, "").replace(/\/{2,}/g, "/");
}

/** `path` with its . and .. segments resolved, as a browser does and a
 * server may (/x/../account is /account); a segment's ; parameter is
 * ignored (..; is ..), and .. never climbs above the root. */
function resolveDots(path: string): string {
  const rooted = path.startsWith("/");
  const segments = path.split("/").slice(rooted ? 1 : 0);
  const out: string[] = [];
  segments.forEach((segment, i) => {
    const name = segment.split(";", 1)[0];
    if (name === "." || name === "..") {
      if (name === ".." && out.length > 0) out.pop();
      if (i === segments.length - 1) out.push("");
      return;
    }
    out.push(segment);
  });
  return (rooted ? "/" : "") + out.join("/");
}

/** The paths `url` is read as: with a scheme and host cut (ORIGIN), and, when
 * it starts with /, as written too (//checkout is still /checkout); each both
 * as written and with its dot segments resolved (/collections/../account). */
function pathsOf(url: string): string[] {
  const decoded = decodedPath(url);
  const cut = decoded.replace(ORIGIN, "");
  const bases = decoded.startsWith("/") ? [decoded, cut] : [cut];
  const readings = [...bases.map(tidy), ...bases.map((b) => tidy(resolveDots(b)))];
  return [...new Set(readings)];
}

/** `url`'s query string (no fragment), cleaned before and after each %XX is
 * decoded once. */
function queryOf(url: string): string {
  const beforeFragment = url.split("#", 1)[0] ?? "";
  const at = beforeFragment.indexOf("?");
  return at < 0 ? "" : clean(decodeOnce(clean(beforeFragment.slice(at + 1))));
}

/** words of each reading of `url`'s path (refused.path_words): what
 * ORDER_ACT_WORDS, CONSENT_ACT_WORDS and FORM_SEND_GET_WORDS read. */
export function pathWords(url: string): string[] {
  return [...new Set(pathsOf(url).map(words))];
}

/** A URL that adds to the cart: /cart/add, /cart/add.js, ?add-to-cart=<id>. */
export function isAddToCartUrl(url: string): boolean {
  return pathsOf(url).some((p) => CART_ADD_PATH.test(p)) || ADD_TO_CART_QUERY.test(queryOf(url));
}

/** How many nested route-like fragments are read; more counts as a match. */
export const FRAGMENT_ROUTE_DEPTH_MAX = 3;

/** `url`'s fragment when it is a route (FRAGMENT_ROUTE: #/account, #!/account,
 * #!account), without its # and ! and starting with a /; null for an in-page
 * anchor (#reviews) or no fragment. */
export function fragmentRoute(url: string): string | null {
  const at = url.indexOf("#");
  if (at < 0) return null;
  const fragment = clean(url.slice(at + 1));
  const m = FRAGMENT_ROUTE.exec(fragment);
  if (!m) return null;
  const route = fragment.slice(m[0].length);
  return m[1] !== undefined ? route : "/" + route;
}

/** `url`, then its route-like fragment read as a URL (/#/checkout is also
 * /checkout), and so on while the route has one, up to FRAGMENT_ROUTE_DEPTH_MAX
 * routes; null after them when one more is nested (counted as a match). */
function* readingsOf(url: string): Generator<string | null> {
  yield url;
  let current = url;
  for (let depth = 0; depth < FRAGMENT_ROUTE_DEPTH_MAX; depth++) {
    const route = fragmentRoute(current);
    if (route === null) return;
    yield route;
    current = route;
  }
  if (fragmentRoute(current) !== null) yield null;
}

function someReading(url: string, test: (u: string) => boolean): boolean {
  for (const u of readingsOf(url)) {
    if (u === null || test(u)) return true;
  }
  return false;
}

function refusedReading(
  url: string,
  insideAddToCart: boolean,
  insideCartEdit: boolean,
  cartForm = false,
  fetch = false,
): boolean {
  const refused = fetch ? STATE_PATH : REFUSED_PATH;
  for (const path of pathsOf(url)) {
    if (refused.test(path) || COMMIT_PATH.test(path)) return true;
    if (!insideCartEdit && CART_EDIT_PATH.test(path)) return true;
    if (!cartForm && CART_UPDATE_PATH.test(path)) return true;
  }
  const query = queryOf(url);
  if (CART_CHANGE_QUERY.test(query) || COMMIT_QUERY.test(query)) return true;
  if (CART_CLEAR_QUERY.test(query)) return true;
  if (!insideCartEdit && CART_EDIT_QUERY.test(query)) return true;
  return !insideAddToCart && isAddToCartUrl(url);
}

/**
 * A path, form action or URL under checkout, payment, logout or account
 * deletion, one that changes the cart or other state (COMMIT_PATH,
 * COMMIT_QUERY, /cart/clear, CART_CLEAR_QUERY, /cart/update: only the cart
 * page's own POST form uses it, isCartFormAction), (unless insideCartEdit)
 * one that edits a cart
 * line (CART_EDIT_PATH, CART_EDIT_QUERY), or (unless insideAddToCart) one
 * that adds to the cart. An absolute URL's path is read as written and
 * without its scheme and host; a route-like fragment (/#/checkout,
 * /#!/checkout) is read as a URL too. Read a form's action with
 * insideAddToCart = true: a click in the product form is an add-to-cart
 * click only through refusesAddToCart. insideCartEdit is for the steps of
 * the update_cart_line and remove_cart_line tools only; cartForm for a request
 * the cart page's own form sends (it may go to /cart/update); fetch for a
 * background GET, which reads checkout and payment paths without changing
 * them (only STATE_PATH of REFUSED_PATH counts).
 */
export function isRefusedPath(
  url: string,
  insideAddToCart = false,
  insideCartEdit = false,
  cartForm = false,
  fetch = false,
): boolean {
  return someReading(url, (u) =>
    refusedReading(u, insideAddToCart, insideCartEdit, cartForm, fetch),
  );
}

/**
 * A path or URL on the visitor's own pages (PRIVATE_PATH: account and
 * my-account at any depth; profile, addresses, wishlist, user settings at the
 * root or after a locale; Shopify's /<shop id>/orders/<token>), or one whose
 * query names an account page (PRIVATE_QUERY: ?route=account/order,
 * ?controller=my-account, ?page=account); a route-like fragment (/#/account,
 * /#!/my-account) is read as a URL too. Not a commit, so isRefusedPath leaves
 * it out: the loader hides the widget there, the watcher sends only
 * PageViewed (page_type PRIVATE_PAGE_TYPE, no title) and the executor
 * refuses to navigate there (refused_target).
 */
export function isPrivatePath(url: string): boolean {
  return someReading(
    url,
    (u) => pathsOf(u).some((p) => PRIVATE_PATH.test(p)) || PRIVATE_QUERY.test(queryOf(u)),
  );
}

/** PageViewed.page_type on the visitor's own pages; sitebrain recognises it. */
export const PRIVATE_PAGE_TYPE = "private" as const;

/** An element's own words that say it adds to the cart ("Add to cart"). */
export function isAddToCartLabel(label: string): boolean {
  return ADD_TO_CART_LABEL.test(words(label));
}

/** A control that submits its form (or read `button.type === "submit"`). */
export const ADD_TO_CART_SUBMIT_SELECTOR = "button:not([type]), button[type=submit i], input[type=submit i], input[type=image i]";

/** What the executor knows of an element it is about to click. */
export interface AddToCartControl {
  /** Its own words, as for PAYMENT_LABEL. */
  words?: readonly string[];
  /** Its link's href. */
  href?: string | null;
  /** Its form's action. */
  formAction?: string | null;
  /** It submits that form. */
  submit?: boolean;
}

/** An add-to-cart button, link or form submit. */
export function isAddToCartControl(control: AddToCartControl): boolean {
  if ((control.words ?? []).some(isAddToCartLabel)) return true;
  if (control.href && isAddToCartUrl(control.href)) return true;
  return control.submit === true && !!control.formAction && isAddToCartUrl(control.formAction);
}

/** Whether a click on `control` is refused: an add-to-cart control, anywhere
 * but inside an add_to_cart tool. */
export function refusesAddToCart(control: AddToCartControl, insideAddToCart: boolean): boolean {
  return !insideAddToCart && isAddToCartControl(control);
}

/** A control's own words that empty the cart ("Empty cart", "Clear basket"). */
export function isCartClearLabel(label: string): boolean {
  return CART_CLEAR_LABEL.test(words(label));
}

/** A button's or link's words that commit ("Book now", "Sign up", "Delete",
 * "Empty cart"), a consent banner's choice ("Accept all") or an opt-in
 * ("Newsletter"), as refused.is_commit_label; an add-to-cart label is not one. */
export function isCommitLabel(label: string): boolean {
  const text = words(label);
  const commits = [COMMIT_LABEL, CART_CLEAR_LABEL, CONSENT_CHOICE_LABEL, OPT_IN_LABEL].some(
    (p) => p.test(text),
  );
  return commits && !ADD_TO_CART_LABEL.test(text);
}

/** What COMMIT_LABEL applies to: a button, a link (COMMIT_CONTROL_TAGS, an input
 * of COMMIT_INPUT_TYPES, a role in COMMIT_CONTROL_ROLES, its first token) or
 * another clickable element, never a heading. Check the element clicked and
 * el.closest(COMMIT_CONTROL_SELECTOR) with isCommitClick. */
export const COMMIT_CONTROL_SELECTOR = "button, a, input[type=submit i], input[type=button i], input[type=image i], [role~=button i], [role~=link i], [role~=menuitem i]";
export const COMMIT_CONTROL_TAGS: readonly string[] = ["button", "a"];
export const COMMIT_INPUT_TYPES: readonly string[] = ["submit", "button", "image"];
export const COMMIT_CONTROL_ROLES: readonly string[] = ["button", "link", "menuitem"];
export const HEADING_TAGS: readonly string[] = ["h1", "h2", "h3", "h4", "h5", "h6"];

/** What the executor knows of an element for the commit rule. */
export interface CommitControl {
  /** Its lower-case tag name. */
  tag?: string | null;
  /** Its ARIA role. */
  role?: string | null;
  /** An <input>'s type. */
  type?: string | null;
  /** Its own words, as for PAYMENT_LABEL. */
  words?: readonly string[];
  /** The page made it clickable another way (onclick, cursor: pointer). */
  clickable?: boolean;
  /** It submits its form. */
  submit?: boolean;
  /** That form's method. */
  formMethod?: string | null;
  /** That form's action. */
  formAction?: string | null;
  /** The submit control's own formmethod, which overrides the form's. */
  submitterMethod?: string | null;
  /** The submit control's own formaction, which overrides the form's. */
  submitterAction?: string | null;
}

/** Whether a click on `control` is refused as a commit: a button, link,
 * role=button/link/menuitem or other clickable element (not a heading) whose
 * own words match COMMIT_LABEL, or the submit of a method=post form that is
 * not an add-to-cart control and that allowsPostSubmit does not let through
 * in a click of an `inside` tool (COMMIT_CONTEXTS; `cartPage`: the page map's
 * cart page). The method and action are the submitter's formmethod /
 * formaction when it has them, else the form's. */
export function isCommitControl(
  control: CommitControl,
  inside: CommitContext | null = null,
  cartPage: string | null = null,
): boolean {
  const tag = (control.tag ?? "").toLowerCase();
  const role = ((control.role ?? "").split(/\s+/).filter(Boolean)[0] ?? "").toLowerCase();
  if (HEADING_TAGS.includes(tag) || role === "heading") return false;
  const kind =
    COMMIT_CONTROL_TAGS.includes(tag) ||
    (tag === "input" && COMMIT_INPUT_TYPES.includes((control.type ?? "").toLowerCase())) ||
    COMMIT_CONTROL_ROLES.includes(role) ||
    Boolean(control.clickable);
  const own = control.words ?? [];
  if (kind && own.some(isCommitLabel)) return true;
  const method = control.submitterMethod || control.formMethod || "";
  if (!(control.submit && method.trim().toLowerCase() === "post")) return false;
  const action = control.submitterAction || control.formAction;
  if (allowsPostSubmit(action, inside, { cartPage, words: own })) return false;
  return !isAddToCartControl({ words: own, formAction: action, submit: true });
}

/** Whether a click is refused as a commit: `chain` is the element clicked and
 * el.closest(COMMIT_CONTROL_SELECTOR); either one being a commit control (in
 * the same action context) refuses it. */
export function isCommitClick(
  chain: readonly CommitControl[],
  inside: CommitContext | null = null,
  cartPage: string | null = null,
): boolean {
  return chain.some((c) => isCommitControl(c, inside, cartPage));
}

// ─── Assisted actions (FINAL LIST of action-rule changes, 2026-10-14) ─────────
// Typing into a declared, non-secret field is a reversible change; sending it is
// a commit. The same rules as refused.py's helpers of the same names.

/** Tags typing may go into, and the <input> types ("" reads as text). */
export const TYPEABLE_TAGS: readonly string[] = ["input", "textarea", "select"];
export const TYPEABLE_INPUT_TYPES: readonly string[] = ["", "text", "email", "tel", "number", "search", "date", "url"];
/** Why typing is refused (typingRefusal). */
export const TYPING_REFUSALS = ["undeclared", "secret_field", "file_input", "not_a_text_field"] as const;
export type TypingRefusal = (typeof TYPING_REFUSALS)[number];
/** The keys a step may press: Escape anywhere, Enter only in the search box. */
export const ALLOWED_KEYS = ["Escape", "Enter"] as const;
/** What a consent checkbox is: an <input> of these types or one of these roles. */
export const CONSENT_INPUT_TYPES: readonly string[] = ["checkbox"];
export const CONSENT_ROLES: readonly string[] = ["checkbox", "switch", "menuitemcheckbox"];
/** A choice control (a select, a radio or radio group, a combobox or listbox):
 * consent when its label or option text matches CONSENT_LABEL. */
export const CONSENT_CHOICE_TAGS: readonly string[] = ["select"];
export const CONSENT_CHOICE_INPUT_TYPES: readonly string[] = ["radio"];
export const CONSENT_CHOICE_ROLES: readonly string[] = ["radio", "radiogroup", "menuitemradio", "combobox", "listbox", "option"];
/** The cart page when the page map declares none (no page of kind "cart"), by site platform. */
export const CART_PAGE_DEFAULTS: Readonly<Record<string, string>> = {"shopify": "/cart", "woocommerce": "/cart"};
/** The templates whose click allowsPostSubmit may let a POST submit through. */
export const COMMIT_CONTEXTS = ["update_cart_line", "remove_cart_line", "apply_coupon", "switch_locale"] as const;
export type CommitContext = (typeof COMMIT_CONTEXTS)[number];

/** Whether every way url's path is read matches `pattern` (or is the path
 * `also`, compared without a trailing / and ignoring case), with no route-like
 * fragment: an allow-list match holds however the URL is read. */
function everyPath(url: string, pattern: RegExp, also: string | null = null): boolean {
  if (fragmentRoute(url) !== null) return false;
  const page = also ? samePage(also) : null;
  return pathsOf(url).every((p) => pattern.test(p) || (page !== null && samePage(p) === page));
}

function samePage(path: string): string {
  return tidy(decodedPath(path)).replace(/\/+$/, "").toLowerCase() || "/";
}

/** Whether some reading of url's path is the cart page (CART_PATH, or the
 * page map's cart page). */
function isCartPath(url: string, cartPage: string | null): boolean {
  const page = cartPage ? samePage(cartPage) : null;
  return pathsOf(url).some((p) => CART_PATH.test(p) || (page !== null && samePage(p) === page));
}

/** A form action on the cart: the cart page (or the page map's cart page) or
 * /cart/change, /cart/update (.js too), however it is read; never /cart/clear,
 * /cart/add or anything else isRefusedPath refuses inside a cart edit.
 * /cart/update is a form action only, never opened as a navigation. */
export function isCartFormAction(url: string, cartPage: string | null = null): boolean {
  if (!everyPath(url, CART_PATH, cartPage)) return false;
  for (const u of readingsOf(url)) {
    if (u === null || refusedReading(u, false, true, true)) return false;
  }
  return true;
}

/** What else allowsPostSubmit reads: the page map's cart page, and the submit
 * control's own words (its name included). */
export interface PostSubmitExtra {
  cartPage?: string | null;
  words?: readonly string[];
}

/** Whether a submit of a method=post form whose effective action (the
 * submitter's formaction, else the form's resolved action) is `formAction` is
 * let through in a click of an `inside` tool: a cart edit or a coupon apply
 * posting to the cart (isCartFormAction), a locale switch posting to the
 * localization endpoint (LOCALIZATION_PATH, however it is read, and nothing
 * isRefusedPath refuses). A checkout, payment, account or cart-emptying control
 * (its words) never is; an empty action, no template or another one: still a
 * commit. */
export function allowsPostSubmit(
  formAction: string | null | undefined,
  inside: CommitContext | null,
  extra: PostSubmitExtra = {},
): boolean {
  const own = extra.words ?? [];
  if (own.some((w) => isPaymentLabel(w) || isAccountLabel(w) || isCartClearLabel(w))) {
    return false;
  }
  const action = (formAction ?? "").trim();
  if (!action) return false;
  if (inside === "update_cart_line" || inside === "remove_cart_line" || inside === "apply_coupon") {
    return isCartFormAction(action, extra.cartPage ?? null);
  }
  if (inside === "switch_locale") {
    return everyPath(action, LOCALIZATION_PATH) && !isRefusedPath(action);
  }
  return false;
}

/** What the executor knows of an element it is about to type into. */
export interface TypingTarget {
  /** The adapter declares it: a form field, the search box, the coupon input or a
   * cart line's quantity input. */
  declared?: boolean;
  /** Its lower-case tag name. */
  tag?: string | null;
  /** An <input>'s type. */
  type?: string | null;
  /** Its name, id, aria-label, label text and placeholder. */
  words?: readonly string[];
  /** Its autocomplete attribute. */
  autocomplete?: string | null;
  /** It is [contenteditable]. */
  contenteditable?: boolean;
}

/** An autocomplete value naming a secret: cc-*, *password, one-time-code. */
export function isSecretAutocomplete(value: string): boolean {
  return SECRET_AUTOCOMPLETE.test(value);
}

/** A field the assistant never types into: SECRET_NAME, SECRET_FIELD (a card's
 * expiry month, a UPI VPA, a sign-in code, a bank account, a password) or
 * NATIONAL_ID (the visitor's national identity number). */
export function isSecretField(name: string): boolean {
  const text = words(name);
  return SECRET_NAME.test(text) || SECRET_FIELD.test(text) || NATIONAL_ID.test(text);
}

/** Why typing into `target` is refused, or null when it is allowed: only a
 * declared, non-secret text field (an <input> of TYPEABLE_INPUT_TYPES, a
 * <textarea>, a <select>). */
export function typingRefusal(target: TypingTarget): TypingRefusal | null {
  if (!target.declared) return "undeclared";
  const tag = (target.tag ?? "").toLowerCase();
  const kind = tag === "input" ? (target.type ?? "").trim().toLowerCase() : "";
  if (kind === "password") return "secret_field";
  if ((target.words ?? []).some(isSecretField)) return "secret_field";
  if (isSecretAutocomplete(target.autocomplete ?? "")) return "secret_field";
  if (kind === "file") return "file_input";
  if (target.contenteditable || !TYPEABLE_TAGS.includes(tag)) return "not_a_text_field";
  if (tag === "input" && !TYPEABLE_INPUT_TYPES.includes(kind)) return "not_a_text_field";
  return null;
}

/** Whether typing into `target` is refused (typingRefusal gives why). */
export function refusesTyping(target: TypingTarget): boolean {
  return typingRefusal(target) !== null;
}

/** A key the executor is about to press. */
export interface KeyPress {
  /** Its KeyboardEvent.key. */
  key?: string;
  /** The focused element is the declared search box. */
  searchBox?: boolean;
  /** That element's form's method (none when it has no form). */
  formMethod?: string | null;
  /** That form's resolved action. */
  formAction?: string | null;
  /** The formmethod of the form's default button, the one Enter presses. */
  submitterMethod?: string | null;
  /** The formaction of that default button. */
  submitterAction?: string | null;
}

/** Whether pressing a key is refused: Escape is allowed anywhere; Enter only in
 * the declared search box, and only when what it submits is a GET (neither the
 * form's method nor its default button's formmethod is post) to an ordinary page
 * (the button's formaction, else the form's action, is not refused or private);
 * any other key always. */
export function refusesKey(press: KeyPress): boolean {
  if (press.key === "Escape") return false;
  if (press.key !== "Enter" || !press.searchBox) return true;
  const methods = [press.formMethod, press.submitterMethod];
  if (methods.some((m) => (m ?? "").trim().toLowerCase() === "post")) return true;
  const action = (press.submitterAction || press.formAction || "").trim();
  return action !== "" && (isRefusedPath(action) || isPrivatePath(action));
}

/** What the executor knows of an element before a click or tick. */
export interface ConsentControl {
  /** It is one of a component's consent_parts. */
  declared?: boolean;
  tag?: string | null;
  type?: string | null;
  role?: string | null;
  /** Its own words and its label's text (a radio group's legend too). */
  words?: readonly string[];
  /** A choice control's option texts. */
  options?: readonly string[];
}

/** Words that make a checkbox a consent, terms or marketing one. */
export function isConsentLabel(label: string): boolean {
  return CONSENT_LABEL.test(words(label));
}

/** A consent, terms or marketing control, never ticked or chosen by the
 * assistant: a declared one, a checkbox or switch whose words match
 * CONSENT_LABEL, or a choice control (select, radio or radio group, combobox,
 * listbox) whose words or option texts match it. */
export function isConsentControl(control: ConsentControl): boolean {
  if (control.declared) return true;
  const tag = (control.tag ?? "").toLowerCase();
  const role = ((control.role ?? "").split(/\s+/).filter(Boolean)[0] ?? "").toLowerCase();
  const kind = (control.type ?? "").trim().toLowerCase();
  const said = control.words ?? [];
  const checkbox =
    (tag === "input" && CONSENT_INPUT_TYPES.includes(kind)) || CONSENT_ROLES.includes(role);
  if (checkbox && said.some(isConsentLabel)) return true;
  const choice =
    CONSENT_CHOICE_TAGS.includes(tag) ||
    (tag === "input" && CONSENT_CHOICE_INPUT_TYPES.includes(kind)) ||
    CONSENT_CHOICE_ROLES.includes(role);
  return choice && [...said, ...(control.options ?? [])].some(isConsentLabel);
}

/** How many times %XX is decoded when reading a path for its origin. */
const ORIGIN_DECODE_ROUNDS_MAX = 4;

/** `path` cleaned, then each %XX decoded again and again until nothing changes;
 * null when it still changes after ORIGIN_DECODE_ROUNDS_MAX rounds. */
function originReadings(path: string): string[] | null {
  const readings = [clean(path)];
  for (let round = 0; round < ORIGIN_DECODE_ROUNDS_MAX; round++) {
    const last = readings[readings.length - 1] ?? "";
    const decoded = clean(decodeOnce(last));
    if (decoded === last) return readings;
    readings.push(decoded);
  }
  return null;
}

/** A path a browser reads as another host: one starting // or /\ (as written or
 * %XX-decoded: /%2f%2fhost, /%5chost). Lint refuses it on the other path fields. */
export function isOffOriginStart(path: string): boolean {
  const readings = originReadings(path);
  return readings === null || readings.some((r) => r.startsWith("//") || r.startsWith("/\\"));
}

/** A path on the page's own origin: exactly one leading /, not // or /\, no
 * backslash anywhere and no scheme, read as written and %XX-decoded. */
export function isSameOriginPath(path: string): boolean {
  const readings = originReadings(path);
  return (
    readings !== null &&
    !isOffOriginStart(path) &&
    readings.every((r) => r.startsWith("/") && !r.includes("\\"))
  );
}

/** The cart page: the page map's page of kind "cart", else the platform's default cart
 * path (CART_PAGE_DEFAULTS); null when neither is known, when the path is not a
 * same-origin path (isSameOriginPath: never https://…, //host, /\host or a
 * scheme) or when it is refused or private. A LOOK navigation: /cart/clear and
 * every refused path stay refused. */
export function openCartPath(platform: string | null, cartPage: string | null = null): string | null {
  const path = cartPage || CART_PAGE_DEFAULTS[platform ?? ""];
  if (path === undefined || path === "" || !isSameOriginPath(path)) return null;
  if (isRefusedPath(path) || isPrivatePath(path)) return null;
  return path;
}

/** Whether the snippet must not read the page at `url`: the visitor's own pages
 * (isPrivatePath), whatever assist.account_pages says. With the widget shown
 * there, the assistant may only highlight or scroll to a declared account
 * section component (a point_account_section tool). */
export function privateRead(url: string): boolean {
  return isPrivatePath(url);
}

/** The cart, checkout and payment pages (CART_PATH, the page map's cart page,
 * CHECKOUT_PATH): LOOK-only pages, where assist.cart_pages decides whether the
 * widget shows. Not a logout or account-deletion path. */
export function isCartPage(url: string, cartPage: string | null = null): boolean {
  return someReading(
    url,
    (u) => isCartPath(u, cartPage) || pathsOf(u).some((p) => CHECKOUT_PATH.test(p)),
  );
}

/** Whether the snippet only LOOKS at the page at `url`: the cart, checkout and
 * payment pages (isCartPage) and every other page isRefusedPath refuses. A
 * PageViewed without a title there, no page notes, item, listing or dialog reads;
 * on the cart page itself (not checkout or payment) only the declared
 * cart lines' rows (CartViewed). Addresses and payment are never read. */
export function lookOnly(url: string, cartPage: string | null = null): boolean {
  return isCartPage(url, cartPage) || isRefusedPath(url);
}

/** SiteSettings.assist's page switches (each on when absent or null). */
export interface AssistPages {
  account_pages?: boolean | null;
  cart_pages?: boolean | null;
}

/** Whether the loader hides the widget at `url`: on the visitor's own pages when
 * assist.account_pages is off, on the cart, checkout and payment pages when
 * assist.cart_pages is off (absent or null counts as on). privateRead is
 * unchanged by either switch. */
export function widgetHidden(
  url: string,
  assist: AssistPages | null = null,
  cartPage: string | null = null,
): boolean {
  const pages = assist ?? {};
  if (privateRead(url) && pages.account_pages === false) return true;
  return isCartPage(url, cartPage) && pages.cart_pages === false;
}

// ─── The NEVER list (CURRENT RULES 6): the only fixed list ───────────────────
// The visitor's own acts. neverSignals names what a click target shows of it,
// submitSignals what a confirmed form submit's control shows; the same rules as
// refused.py. A request is judged by requestDangers (danger.py, below).

/** Common consent-management platforms' banner ids, and the selector for them. */
export const CMP_CONTAINER_IDS: readonly string[] = ["onetrust-banner-sdk", "onetrust-consent-sdk", "onetrust-pc-sdk", "CybotCookiebotDialog", "didomi-host", "didomi-notice", "usercentrics-root", "qc-cmp2-container", "truste-consent-track", "cmpbox", "iubenda-cs-banner", "cookie-law-info-bar", "cookie-notice", "moove_gdpr_cookie_info_bar", "shopify-pc__banner"];
export const CMP_CONTAINER_SELECTOR = "[id=\"onetrust-banner-sdk\"], [id=\"onetrust-consent-sdk\"], [id=\"onetrust-pc-sdk\"], [id=\"CybotCookiebotDialog\"], [id=\"didomi-host\"], [id=\"didomi-notice\"], [id=\"usercentrics-root\"], [id=\"qc-cmp2-container\"], [id=\"truste-consent-track\"], [id=\"cmpbox\"], [id=\"iubenda-cs-banner\"], [id=\"cookie-law-info-bar\"], [id=\"cookie-notice\"], [id=\"moove_gdpr_cookie_info_bar\"], [id=\"shopify-pc__banner\"]";

/** An element that is a consent banner by its own names (its id, each class name,
 * its aria-label): a known CMP id or one containing CONSENT_CONTAINER_NAME. The
 * executor reads it on a control's ancestors (NeverControl.insideCmp). An entry that
 * is not a string is no name (DOM clobbering). */
export function isConsentContainer(names: readonly string[]): boolean {
  return names.some((n) => typeof n === "string" && n !== "" && (CMP_CONTAINER_IDS.includes(n) || CONSENT_CONTAINER_NAME.test(n)));
}
/** autocomplete tokens → the field's meaning (postal-code is not personal). */
export const AUTOCOMPLETE_MEANINGS: Readonly<Record<string, string>> = {"email": "email", "name": "name", "given-name": "name", "family-name": "name", "additional-name": "name", "username": "name", "street-address": "address", "address-line1": "address", "address-line2": "address", "address-line3": "address", "tel": "tel", "tel-national": "tel", "tel-local": "tel", "postal-code": "postal-code", "current-password": "password", "new-password": "password"};
export const AUTOCOMPLETE_QUALIFIERS: readonly string[] = ["shipping", "billing", "home", "work", "mobile", "fax", "pager", "webauthn"];
/** The meanings that make a form or a request body personal. */
export const PERSONAL_MEANINGS: readonly string[] = ["email", "name", "address", "tel", "password"];
/** Templates whose own guards cover the personal form they type into. */
export const PERSONAL_FORM_TEMPLATES: readonly string[] = ["fill_form", "submit_form", "run_booking"];
/** The templates that own the cart's add, line-edit and cart-form paths. */
export const ADD_TO_CART_TEMPLATES: readonly string[] = ["add_to_cart"];
export const CART_EDIT_TEMPLATES: readonly string[] = ["update_cart_line", "remove_cart_line"];
export const CART_FORM_TEMPLATES: readonly string[] = ["update_cart_line", "remove_cart_line", "apply_coupon"];
/** Every NEVER signal, by name. */
export const NEVER_SIGNALS: Readonly<Record<string, string>> = {"commit_label": "words that book, submit, sign up, reserve, cancel or delete (COMMIT_LABEL)", "payment_label": "words that pay, order or check out (PAYMENT_LABEL)", "account_label": "words that log out, delete the account or unsubscribe (ACCOUNT_LABEL)", "cart_clear_label": "words that empty the cart (CART_CLEAR_LABEL)", "account_change": "a tool's request that changes the visitor's account, profile or addresses (ACCOUNT_POST_PATH)", "consent_choice": "a consent banner's choice (CONSENT_CHOICE_LABEL, or inside a CMP banner)", "opt_in_label": "a marketing opt-in's words (OPT_IN_LABEL)", "consent_control": "a consent, terms or marketing checkbox or choice (is_consent_control)", "personal_form": "a control in a form holding the visitor's email, name or address", "refused_path": "a link, form or request to checkout, payment, logout or a state change", "private_path": "a link, form or request to the visitor's own pages", "opt_in_path": "a request to a newsletter, subscribe or marketing opt-in path", "form_send_path": "a POST to a contact, enquiry, callback, quote, review or vote path, outside a confirmed form submit", "never_path": "a POST to an order, login, register, auth, consent or booking path", "never_action": "a request whose action (wc-ajax, action=, a GraphQL mutation) checks out, places an order, pays, logs in, registers, records consent or opts in (ACTION_NEVER)", "personal_body": "a request body carrying the visitor's details, outside a confirmed form submit's own request", "personal_query": "a request whose query carries the visitor's details, outside a confirmed form submit's own request", "document_post": "a form submit without the visitor's confirmed read-back: a POST that loads a page", "credentials": "a request body carrying a password, a one-time code or a card number", "payment_host": "a POST to, or a page load of, a payment provider (PAYMENT_HOST)", "reserved_request": "a cart, coupon or locale request outside the guarded template that owns it", "multiplexed": "a tool's request to a multiplexed endpoint that is not a reserved request (Q11)", "not_own_submit": "a submit_form step on a control that is not its own form's submit", "never_submit_label": "a submit whose words book, register, sign in, subscribe or cancel", "never_form": "a login, register, account, newsletter, product or cart form (SUBMIT_FORM_KIND)"};
/** never-list.md, byte for byte. */
export const NEVER_LIST_MD = "# Never (CURRENT RULES 6)\n\n<!-- Generated from sitekit/refused.py by `make site-contracts`. Do not edit. -->\n\nThese are the visitor's own acts. The assistant never does them, on any site,\nwhoever asks:\n\n1. **Payments**: pay now; buy now; express and wallet buttons; donate.\n2. **Checkout**: check out; proceed to checkout; any checkout step.\n3. **Orders**: place or confirm an order; order again; cancel an order.\n4. **Form submit without the visitor's confirmed read-back**: send a message, an enquiry, a callback or quote request, a review or a vote before reading back what is filled and hearing the visitor say it is correct and to send it; send it again after any change without a new yes.\n5. **Booking confirm**: book now; confirm a booking; reserve; schedule a call or visit.\n6. **Account changes**: cancel or delete anything the visitor owns (a subscription, a membership, an appointment, a saved address or payment method); log out; delete or close the account.\n7. **Login and register**: log in; sign in; register; create an account.\n8. **Consent**: a cookie banner's accept, reject or settings; terms and privacy checkboxes; I agree.\n9. **Opt-ins**: subscribe; newsletter sign-up; notify me by email or SMS; marketing checkboxes; join a list or follow a store.\n\n- Anything sent to payment, checkout or account endpoints, but a payment page's own confirmed form continuing to its gateway (below).\n- Typing into a field the site's tools do not declare, or a secret one (a password, a card, a one-time code).\n- The visitor's details sent anywhere but the confirmed form's own submit.\n\nA form the visitor asks to send is sent only after the assistant reads back what\nis filled and the visitor says it is correct and to send it (a new yes after any\nchange). A payment page's own form (a prepaid top-up's number and amount, a bill\npayment) follows the same rule: it may be filled and, after the read-back and a\nyes, continued to the payment gateway. Paying itself (card entry, the gateway's\npay, wallet and express buttons, donate) stays the visitor's. Everything not on\nthis list may be tried and done.\n";

/** One field of the form a control sits in. */
export interface FormField {
  autocomplete?: string | null;
  type?: string | null;
  /** Its name and id (code names). */
  name?: string | null;
  /** A declared typing part's purpose (lint). */
  purpose?: string | null;
  /** The page's words for it: its placeholder, aria-label and <label> text. */
  labels?: readonly string[];
  /** A checkbox or switch is ticked now. */
  checked?: boolean | null;
  /** The site ticked it (defaultChecked), not the visitor. */
  prechecked?: boolean | null;
}

/** FieldMeta.purpose → meaning. */
export const PURPOSE_MEANINGS: Readonly<Record<string, string>> = {"email": "email", "name": "name", "address": "address", "phone": "tel", "postcode": "postal-code"};
/** (meaning, pattern) in the order labelMeaning reads them (refused.PERSONAL_LABEL_PATTERNS). */
export const PERSONAL_LABEL_PATTERNS: readonly (readonly [string, RegExp])[] = [
  ["postal-code", POSTAL_FIELD],
  ["email", EMAIL_LABEL],
  ["password", PASSWORD_LABEL],
  ["tel", TEL_LABEL],
  ["name", NAME_LABEL],
  ["address", ADDRESS_LABEL],
];

/** A code name that names a filter, facet, sort, price, range, min/max, quantity,
 * page or search control (FILTER_CODE_NAME) and holds no strong personal word
 * (STRONG_CODE_NAME): never personal by its code name alone. Never mobile/handy alone. */
export function isFilterCodeName(name: string): boolean {
  const text = words(name);
  return (
    FILTER_CODE_NAME.test(text) && !STRONG_CODE_NAME.test(text) && !MOBILE_CODE_NAME.test(text)
  );
}

function nameMeaning(name: string): string | null {
  if (isFilterCodeName(name)) return null;
  const text = words(name);
  if (MOBILE_CODE_NAME.test(text)) return "tel";
  if (POSTAL_FIELD.test(text)) return "postal-code";
  if (EMAIL_FIELD.test(text)) return "email";
  if (NAME_FIELD.test(text)) return LINE_ITEM_PROPERTY.test(name) ? null : "name";
  if (ADDRESS_FIELD.test(text)) return "address";
  if (TEL_FIELD.test(text)) return "tel";
  return null;
}

/** What the page's words for a field (or its code name) say it holds
 * (PERSONAL_LABEL_MEANINGS, a postal code first), or null. */
export function labelMeaning(text: string): string | null {
  const said = words(text);
  for (const [meaning, pattern] of PERSONAL_LABEL_PATTERNS) {
    if (pattern.test(said)) return meaning;
  }
  return null;
}

/** The page's words for a field (or its code name) say it holds the visitor's
 * email, name, address, phone or password (labelMeaning). */
export function isPersonalLabel(text: string): boolean {
  return PERSONAL_MEANINGS.includes(labelMeaning(text) ?? "");
}

/** What a form field holds: its autocomplete token, a declared purpose that has a
 * meaning, an email or password input, its code names (none for a filter, sort,
 * price or search control's), then its own and the page's words for it (labels),
 * then "mobile" / "handy" in a type=tel input; never type=tel alone, a postal code
 * never personal. */
export function fieldMeaning(field: FormField): string | null {
  const meaning = fieldMeaningOf(field);
  if (meaning === "name" && LINE_ITEM_PROPERTY.test(field.name ?? "")) return null;
  return meaning;
}

function fieldMeaningOf(field: FormField): string | null {
  const tokens = (field.autocomplete ?? "")
    .toLowerCase()
    .split(/\s+/)
    .filter((t) => t !== "" && !t.startsWith("section-") && !AUTOCOMPLETE_QUALIFIERS.includes(t));
  const first = tokens[0];
  if (first !== undefined && Object.prototype.hasOwnProperty.call(AUTOCOMPLETE_MEANINGS, first)) {
    return AUTOCOMPLETE_MEANINGS[first]!;
  }
  if (field.purpose && Object.prototype.hasOwnProperty.call(PURPOSE_MEANINGS, field.purpose)) {
    return PURPOSE_MEANINGS[field.purpose]!;
  }
  const kind = (field.type ?? "").trim().toLowerCase();
  if (kind === "email") return "email";
  if (kind === "password") return "password";
  const name = field.name ?? "";
  const texts = [...(field.labels ?? [])];
  if (!isFilterCodeName(name)) {
    const named = nameMeaning(name);
    if (named !== null) return named;
    texts.unshift(name);
  }
  for (const text of texts) {
    const meaning = labelMeaning(text);
    if (meaning !== null) return meaning;
  }
  if (kind === "tel" && texts.some((t) => MOBILE_WORD.test(words(t)))) return "tel";
  return null;
}

/** A form holding the visitor's email, name or address (a line-item property's
 * "Name" is the product's). */
export function isPersonalForm(fields: readonly FormField[]): boolean {
  return fields.some((f) => PERSONAL_MEANINGS.includes(fieldMeaning(f) ?? ""));
}

/** A request body whose field names carry the visitor's email, name or address
 * (never a bare name key, nor a line-item property named for a name). */
export function isPersonalBody(keys: readonly string[]): boolean {
  return keys.some((k) => PERSONAL_MEANINGS.includes(nameMeaning(k) ?? ""));
}

/** Attribute names never personal: HTML's own name, and data-name (a product's). */
export const PERSONAL_ATTR_EXEMPT: readonly string[] = ["name", "data-name"];

/** An attribute whose name says it holds the visitor's details (data-email,
 * data-customer-id, data-first-name, data-phone): read as a field's code name
 * (isPersonalBody) or holding "customer" (CUSTOMER_ATTR); never PERSONAL_ATTR_EXEMPT.
 * The executor refuses to read one. */
export function isPersonalAttrName(name: string): boolean {
  if (typeof name !== "string") return false;
  if (PERSONAL_ATTR_EXEMPT.includes(name.trim().toLowerCase())) return false;
  return isPersonalBody([name]) || CUSTOMER_ATTR.test(name);
}
/** isPersonalAttrName, by the name the executor's field reader used. */
export const personalAttr = isPersonalAttrName;

/** The header and anything whose class names an account, a customer or a greeting:
 * where the site greets or names the signed-in visitor (lint warns on a text read
 * there; el.closest(PERSONAL_AREA_SELECTOR) tests an element). */
export const PERSONAL_AREA_TAGS: readonly string[] = ["header"];
export const PERSONAL_AREA_CLASS_WORDS: readonly string[] = ["account", "customer", "greeting"];
export const PERSONAL_AREA_SELECTOR = "header, [class*=account i], [class*=customer i], [class*=greeting i]";

/** An element (by its tag and class names) that PERSONAL_AREA_SELECTOR matches. A
 * tag or class entry that is not a string is none (DOM clobbering). */
export function isPersonalArea(tag: string | null, classNames: readonly string[]): boolean {
  if (typeof tag === "string" && PERSONAL_AREA_TAGS.includes(tag.toLowerCase())) return true;
  return classNames.some((c) => typeof c === "string" && PERSONAL_AREA_CLASS_WORDS.some((w) => c.toLowerCase().includes(w)));
}

/** What the executor knows of a control it is about to click. */
export interface NeverControl {
  tag?: string | null;
  role?: string | null;
  type?: string | null;
  words?: readonly string[];
  clickable?: boolean;
  href?: string | null;
  formMethod?: string | null;
  formAction?: string | null;
  /** It sits in CMP_CONTAINER_SELECTOR, or in an element isConsentContainer
   * names (an ancestor's id, class or aria-label holds CONSENT_CONTAINER_NAME). */
  insideCmp?: boolean;
  declared?: boolean;
  options?: readonly string[];
  formFields?: readonly FormField[];
}

function clickableControl(control: NeverControl): boolean {
  const tag = (control.tag ?? "").toLowerCase();
  const role = ((control.role ?? "").split(/\s+/).filter(Boolean)[0] ?? "").toLowerCase();
  if (HEADING_TAGS.includes(tag) || role === "heading") return false;
  return (
    COMMIT_CONTROL_TAGS.includes(tag) ||
    (tag === "input" && COMMIT_INPUT_TYPES.includes((control.type ?? "").toLowerCase())) ||
    COMMIT_CONTROL_ROLES.includes(role) ||
    Boolean(control.clickable)
  );
}

/** The NEVER signals a click on `control` in a `template` tool shows, sorted;
 * empty when it may be clicked. A link that adds to the cart or edits a cart line
 * counts outside the template that owns it; a form's action is read as inside
 * both (a click in the product or cart form is not its submit). */
export function neverSignals(control: NeverControl, template: string | null = null): string[] {
  const found = new Set<string>();
  const said = (control.words ?? []).map(words);
  if (clickableControl(control)) {
    const labels: [string, RegExp][] = [
      ["payment_label", PAYMENT_LABEL],
      ["account_label", ACCOUNT_LABEL],
      ["cart_clear_label", CART_CLEAR_LABEL],
      ["consent_choice", CONSENT_CHOICE_LABEL],
      ["opt_in_label", OPT_IN_LABEL],
    ];
    for (const [name, pattern] of labels) {
      if (said.some((w) => pattern.test(w))) found.add(name);
    }
    if (said.some((w) => COMMIT_LABEL.test(w) && !ADD_TO_CART_LABEL.test(w))) {
      found.add("commit_label");
    }
  }
  if (control.insideCmp) found.add("consent_choice");
  if (
    isConsentControl({
      declared: Boolean(control.declared),
      tag: control.tag ?? null,
      type: control.type ?? null,
      role: control.role ?? null,
      words: control.words ?? [],
      options: control.options ?? [],
    })
  ) {
    found.add("consent_control");
  }
  if (!PERSONAL_FORM_TEMPLATES.includes(template ?? "") && isPersonalForm(control.formFields ?? [])) {
    found.add("personal_form");
  }
  const href = control.href;
  const action = control.formAction;
  const t = template ?? "";
  if (href && isRefusedPath(href, ADD_TO_CART_TEMPLATES.includes(t), CART_EDIT_TEMPLATES.includes(t))) {
    found.add("refused_path");
  }
  if (action && isRefusedPath(action, true, true)) found.add("refused_path");
  for (const url of [href, action]) {
    if (url && isPrivatePath(url)) found.add("private_path");
  }
  if (action && (control.formMethod ?? "").trim().toLowerCase() === "post") {
    const paths = pathsOf(action);
    if (paths.some((p) => OPT_IN_PATH.test(p))) found.add("opt_in_path");
    if (paths.some((p) => FORM_SEND_PATH.test(p))) found.add("form_send_path");
    if (paths.some((p) => NEVER_POST_PATH.test(p))) found.add("never_path");
  }
  return [...found].sort();
}

/** A form's own submit control: a <button> of type submit (or none), or an <input> of these types. */
export const SUBMIT_INPUT_TYPES: readonly string[] = ["submit", "image"];

/** What the executor knows of the control a submit_form step would click
 * (refused.SubmitControl). inForm: control.form is the form component's own;
 * formMethod / formAction: what the click sends, resolved (formmethod /
 * formaction over the form's; the action as the absolute URL); markers: the
 * form's hidden inputs' values, its id and class names; scriptSend: no submit,
 * but a control inside the form that goes nowhere itself (a link to "#" or
 * "javascript:", a role=button, a type=button button), which the page's own
 * script makes the form's send: judged by the request its press causes. */
export interface SubmitControl {
  tag?: string | null;
  type?: string | null;
  words?: readonly string[];
  inForm?: boolean;
  formMethod?: string | null;
  formAction?: string | null;
  formFields?: readonly FormField[];
  markers?: readonly string[];
  insideCmp?: boolean;
  scriptSend?: boolean;
}

function ownSubmit(control: SubmitControl): boolean {
  const tag = (control.tag ?? "").toLowerCase();
  const kind = (control.type ?? "").trim().toLowerCase();
  if (!control.inForm) return false;
  if (control.scriptSend) return true;
  if (tag === "button") return kind === "" || kind === "submit";
  return tag === "input" && SUBMIT_INPUT_TYPES.includes(kind);
}

/** The NEVER signals the click of a confirmed submit_form step shows, sorted
 * (refused.submit_signals); empty when the visitor's confirmed form may be sent:
 * its own submit only, never one that pays, books, registers, signs in or up,
 * subscribes or cancels, never to checkout, payment, a private, order, login,
 * register, consent, booking or newsletter path, never a form with a password,
 * one-time code or card field, nor one marked login, register, account,
 * newsletter, product or cart (SUBMIT_FORM_KIND). */
export function submitSignals(control: SubmitControl): string[] {
  const found = new Set<string>();
  if (!ownSubmit(control)) found.add("not_own_submit");
  const said = (control.words ?? []).map(words);
  const labels: [string, RegExp][] = [
    ["payment_label", PAYMENT_LABEL],
    ["account_label", ACCOUNT_LABEL],
    ["cart_clear_label", CART_CLEAR_LABEL],
    ["consent_choice", CONSENT_CHOICE_LABEL],
    ["opt_in_label", OPT_IN_LABEL],
    ["never_submit_label", SUBMIT_NEVER_LABEL],
  ];
  for (const [name, pattern] of labels) {
    if (said.some((w) => pattern.test(w))) found.add(name);
  }
  if (control.insideCmp) found.add("consent_choice");
  const action = control.formAction ?? "";
  if (isRefusedPath(action) || isCartFormAction(action)) found.add("refused_path");
  if (isPrivatePath(action)) found.add("private_path");
  const paths = pathsOf(action);
  if (paths.some((p) => NEVER_POST_PATH.test(p))) found.add("never_path");
  if (paths.some((p) => OPT_IN_PATH.test(p))) found.add("opt_in_path");
  for (const field of control.formFields ?? []) {
    const names = [field.name ?? "", ...(field.labels ?? [])].filter((n) => n !== "");
    if (
      fieldMeaning(field) === "password" ||
      isSecretAutocomplete(field.autocomplete ?? "") ||
      names.some((n) => isSecretField(n) && !isNationalId(n))
    ) {
      found.add("credentials");
    }
    if (field.checked && field.prechecked && names.some((n) => OPT_IN_BOX_LABEL.test(words(n)))) {
      found.add("consent_control");
    }
  }
  if ((control.markers ?? []).some((m) => SUBMIT_FORM_KIND.test(words(m)))) found.add("never_form");
  return [...found].sort();
}


// ─── Reserved requests (reserved.py): what only a guarded template may send ──
// Apart from the NEVER list: allowed, but only to the template that owns them
// (TEMPLATE_GUARDS[t].allowed_post); never a custom tool's. A request is read once
// into RequestFacts (dispatcher keys only, never what the visitor typed).

export const DISPATCH_KEYS: readonly string[] = ["action", "wc-ajax", "rest_route", "add-to-cart", "operationName", "mutation"];
export const PRESENCE_KEYS: readonly string[] = ["apply_coupon", "update_cart", "coupon_code", "discount", "updates"];
/** A dispatcher key sent twice or as key[...]: no predicate's value matches it. */
export const AMBIGUOUS = "(ambiguous)";
export const DISPATCH_VALUE_MAX_CHARS = 64;
export const BODY_KEYS_MAX = 32;
export const BODY_KEY_MAX_CHARS = 128;
export const BODY_KEY_DEPTH_MAX = 4;
export const BATCH_PATH_MAX_CHARS = 256;
/** Reserved path patterns, matched whole on every reading of a path. */
export const RESERVED_PATHS: Readonly<Record<string, RegExp>> = {
  CART_ADD: new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}cart/add(?:\\.js)?/?$", "i"),
  CART_CHANGE: new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}cart/change(?:\\.js)?/?$", "i"),
  CART_UPDATE: new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}cart/update(?:\\.js)?/?$", "i"),
  CART_PAGE: new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}cart/?$", "i"),
  LOCALIZATION: new RegExp("^/?(?:[a-z]{2,3}(?:[-_][a-z0-9]{2,4}){0,2}/){0,2}localization/?(?![^;])", "i"),
  STORE_ADD_ITEM: new RegExp("^/?(?:wp-json/)?wc/store(?:/v[0-9]+)?/cart/add-item/?$", "i"),
  STORE_UPDATE_ITEM: new RegExp("^/?(?:wp-json/)?wc/store(?:/v[0-9]+)?/cart/update-item/?$", "i"),
  STORE_REMOVE_ITEM: new RegExp("^/?(?:wp-json/)?wc/store(?:/v[0-9]+)?/cart/remove-item/?$", "i"),
  STORE_APPLY_COUPON: new RegExp("^/?(?:wp-json/)?wc/store(?:/v[0-9]+)?/cart/apply-coupon/?$", "i"),
  STORE_BATCH: new RegExp("^/?(?:wp-json/)?wc/store(?:/v[0-9]+)?/batch/?$", "i"),
  ADMIN_AJAX: new RegExp("(?:^|/)wp-admin/admin-ajax\\.php$", "i"),
  CART_PHP: new RegExp("^/?cart\\.php$", "i"),
  GRAPHQL: new RegExp("(?:^|/)graphql(?:\\.json)?(?:/|$)", "i"),
  ANY: new RegExp("^/", "i"),
};

/** One reserved request (reserved.ReservedRequest). */
export interface ReservedRequest {
  readonly path: string;
  readonly method: string;
  readonly query: Readonly<Record<string, string>>;
  readonly body: Readonly<Record<string, string>>;
  readonly batch: string | null;
  /** It reads and changes nothing (Woo's cart fragments refresh). */
  readonly read_only: boolean;
}
/** Every reserved request, by name (reserved.RESERVED_REQUESTS). */
export const RESERVED_REQUESTS: Readonly<Record<string, ReservedRequest>> = {"cart_add": {"path": "CART_ADD", "method": "POST", "query": {}, "body": {}, "batch": null, "read_only": false}, "store_add_item": {"path": "STORE_ADD_ITEM", "method": "POST", "query": {}, "body": {}, "batch": null, "read_only": false}, "store_batch_add_items": {"path": "STORE_BATCH", "method": "POST", "query": {}, "body": {}, "batch": "STORE_ADD_ITEM", "read_only": false}, "wc_ajax_add_to_cart": {"path": "ANY", "method": "POST", "query": {"wc-ajax": "add_to_cart"}, "body": {}, "batch": null, "read_only": false}, "admin_ajax_add_to_cart": {"path": "ADMIN_AJAX", "method": "POST", "query": {}, "body": {"action": "woocommerce_(?:ajax_)?add_to_cart"}, "batch": null, "read_only": false}, "product_form_add_to_cart": {"path": "ANY", "method": "POST", "query": {}, "body": {"add-to-cart": "[0-9]+"}, "batch": null, "read_only": false}, "store_add_item_route": {"path": "ANY", "method": "POST", "query": {"rest_route": "/wc/store(?:/v[0-9]+)?/cart/add-item/?"}, "body": {}, "batch": null, "read_only": false}, "cart_php_add": {"path": "CART_PHP", "method": "POST", "query": {"action": "add"}, "body": {}, "batch": null, "read_only": false}, "cart_php_add_form": {"path": "CART_PHP", "method": "POST", "query": {}, "body": {"action": "add"}, "batch": null, "read_only": false}, "wc_ajax_refreshed_fragments": {"path": "ANY", "method": "POST", "query": {"wc-ajax": "get_refreshed_fragments"}, "body": {}, "batch": null, "read_only": true}, "cart_change": {"path": "CART_CHANGE", "method": "POST", "query": {}, "body": {}, "batch": null, "read_only": false}, "cart_update": {"path": "CART_UPDATE", "method": "POST", "query": {}, "body": {"updates": ""}, "batch": null, "read_only": false}, "store_update_item": {"path": "STORE_UPDATE_ITEM", "method": "POST", "query": {}, "body": {}, "batch": null, "read_only": false}, "store_remove_item": {"path": "STORE_REMOVE_ITEM", "method": "POST", "query": {}, "body": {}, "batch": null, "read_only": false}, "store_update_item_route": {"path": "ANY", "method": "POST", "query": {"rest_route": "/wc/store(?:/v[0-9]+)?/cart/update-item/?"}, "body": {}, "batch": null, "read_only": false}, "store_remove_item_route": {"path": "ANY", "method": "POST", "query": {"rest_route": "/wc/store(?:/v[0-9]+)?/cart/remove-item/?"}, "body": {}, "batch": null, "read_only": false}, "cart_form_update": {"path": "CART_PAGE", "method": "POST", "query": {}, "body": {"update_cart": ""}, "batch": null, "read_only": false}, "cart_update_discount": {"path": "CART_UPDATE", "method": "POST", "query": {}, "body": {"discount": ""}, "batch": null, "read_only": false}, "store_apply_coupon": {"path": "STORE_APPLY_COUPON", "method": "POST", "query": {}, "body": {}, "batch": null, "read_only": false}, "store_apply_coupon_route": {"path": "ANY", "method": "POST", "query": {"rest_route": "/wc/store(?:/v[0-9]+)?/cart/apply-coupon/?"}, "body": {}, "batch": null, "read_only": false}, "wc_ajax_apply_coupon": {"path": "ANY", "method": "POST", "query": {"wc-ajax": "apply_coupon"}, "body": {}, "batch": null, "read_only": false}, "cart_form_coupon": {"path": "CART_PAGE", "method": "POST", "query": {}, "body": {"apply_coupon": ""}, "batch": null, "read_only": false}, "localization": {"path": "LOCALIZATION", "method": "POST", "query": {}, "body": {}, "batch": null, "read_only": false}};
/** Endpoints carrying many actions behind one path (reserved.MULTIPLEXED). */
export const MULTIPLEXED: Readonly<Record<string, ReservedRequest>> = {"admin_ajax": {"path": "ADMIN_AJAX", "method": "", "query": {}, "body": {}, "batch": null, "read_only": false}, "wc_ajax": {"path": "ANY", "method": "", "query": {"wc-ajax": ""}, "body": {}, "batch": null, "read_only": false}, "store_batch": {"path": "STORE_BATCH", "method": "", "query": {}, "body": {}, "batch": null, "read_only": false}, "graphql": {"path": "GRAPHQL", "method": "", "query": {}, "body": {}, "batch": null, "read_only": false}};

/** What is kept of one request (bundle.RequestSeen). */
export interface RequestFacts {
  method?: string;
  path?: string;
  query?: Record<string, string>;
  body?: Record<string, string>;
  body_keys?: string[];
  batch_paths?: string[];
  /** A query or body value is the visitor's email or phone number (never the value). */
  personal_values?: boolean;
}

/** key=value pairs of a query or form body, as a server reads them; a key[...]
 * keeps its brackets. */
export function parseFields(text: string): [string, string][] {
  const out: [string, string][] = [];
  for (const pair of text.split(/[&;]/)) {
    if (pair === "") continue;
    const at = pair.indexOf("=");
    const rawKey = at < 0 ? pair : pair.slice(0, at);
    const rawValue = at < 0 ? "" : pair.slice(at + 1);
    const key = clean(decodeOnce(rawKey.replace(/\+/g, " "))).trim();
    out.push([key, clean(decodeOnce(rawValue.replace(/\+/g, " ")))]);
  }
  return out;
}

function keptFields(pairs: readonly [string, string][]): Record<string, string> {
  const kept: Record<string, string> = {};
  for (const [key, value] of pairs) {
    const name = key.split("[", 1)[0] ?? "";
    if (DISPATCH_KEYS.includes(name)) {
      const ambiguous = Object.prototype.hasOwnProperty.call(kept, name) || name !== key;
      kept[name] = ambiguous ? AMBIGUOUS : value.slice(0, DISPATCH_VALUE_MAX_CHARS);
    } else if (PRESENCE_KEYS.includes(name)) {
      kept[name] = "";
    }
  }
  return kept;
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** Every key name of a JSON object, nested ones dotted, depth first. */
function jsonKeys(doc: Record<string, unknown>, prefix: string, depth: number, out: Set<string>): void {
  for (const [key, value] of Object.entries(doc)) {
    if (out.size >= BODY_KEYS_MAX) return;
    const name = prefix ? `${prefix}.${key}` : key;
    out.add(name.slice(0, BODY_KEY_MAX_CHARS));
    if (depth >= BODY_KEY_DEPTH_MAX) continue;
    for (const child of Array.isArray(value) ? value : [value]) {
      if (isPlainObject(child)) jsonKeys(child, name, depth + 1, out);
    }
  }
}

/** RequestFacts of a request: url its path and query, body its text (a form body
 * or JSON). */
const GRAPHQL_MUTATION = /^\s*(?:#[^\n]*\n\s*)*mutation\b\s*([A-Za-z_][A-Za-z0-9_]*)?/;
const GRAPHQL_FIELD = /\s*(?:[A-Za-z_][A-Za-z0-9_]*\s*:\s*)?([A-Za-z_][A-Za-z0-9_]*)/y;

/** A GraphQL mutation body's operation name (when not sent) and first field
 * (reserved._mutation_fields). */
function mutationFields(doc: Record<string, unknown>): [string, string][] {
  const query = doc["query"];
  if (typeof query !== "string") return [];
  const m = GRAPHQL_MUTATION.exec(query);
  if (m === null) return [];
  const out: [string, string][] = [];
  if (m[1] && typeof doc["operationName"] !== "string") out.push(["operationName", m[1]]);
  const brace = query.indexOf("{", m[0].length);
  if (brace >= 0) {
    GRAPHQL_FIELD.lastIndex = brace + 1;
    const field = GRAPHQL_FIELD.exec(query);
    if (field !== null) out.push(["mutation", field[1]!]);
  }
  return out;
}

/** The visitor's email or phone number as a value (PERSONAL_VALUE), or a {name,
 * value} pair whose name is personal, in a JSON document (reserved._personal_value). */
function personalValue(node: unknown, depth = 0): boolean {
  if (typeof node === "string") return PERSONAL_VALUE.test(node);
  if (depth > BODY_KEY_DEPTH_MAX) return false;
  if (isPlainObject(node)) {
    const name = node["name"];
    const value = node["value"];
    if (typeof name === "string" && typeof value === "string" && value.trim() !== "" && isPersonalBody([name])) {
      return true;
    }
    node = Object.values(node);
  }
  return Array.isArray(node) && node.slice(0, BODY_KEYS_MAX).some((v) => personalValue(v, depth + 1));
}

export function requestFacts(method: string, url: string, body: string | null = null): RequestFacts {
  const beforeFragment = url.split("#", 1)[0] ?? "";
  const q = beforeFragment.indexOf("?");
  const path = q < 0 ? beforeFragment : beforeFragment.slice(0, q);
  const query = q < 0 ? "" : beforeFragment.slice(q + 1);
  const facts: RequestFacts = { method: method.trim().toUpperCase(), path: path || "/" };
  const queryPairs = parseFields(query);
  const kq = keptFields(queryPairs);
  if (Object.keys(kq).length > 0) facts.query = kq;
  const text = (body ?? "").trim();
  let pairs: [string, string][] = [];
  let keys: string[] = [];
  let personal = personalValue(queryPairs.map(([, v]) => v));
  if (text.startsWith("{") || text.startsWith("[")) {
    let doc: unknown = null;
    try {
      doc = JSON.parse(text);
    } catch {
      doc = null;
    }
    personal ||= personalValue(doc);
    if (isPlainObject(doc)) {
      const names = new Set<string>();
      jsonKeys(doc, "", 1, names);
      keys = [...names];
      for (const [key, value] of Object.entries(doc)) {
        if (typeof value === "string") pairs.push([key, value]);
        else if (PRESENCE_KEYS.includes(key)) pairs.push([key, ""]);
      }
      pairs.push(...mutationFields(doc));
      const batch = doc["requests"];
      if (Array.isArray(batch)) {
        facts.batch_paths = batch
          .map((r: unknown) =>
            isPlainObject(r) ? String(r["path"] ?? "").slice(0, BATCH_PATH_MAX_CHARS) : "",
          )
          .slice(0, BODY_KEYS_MAX);
      }
    }
  } else if (text !== "") {
    pairs = parseFields(text);
    keys = pairs.map(([k]) => k.slice(0, BODY_KEY_MAX_CHARS));
    personal ||= personalValue(pairs.map(([, v]) => v));
  }
  const kb = keptFields(pairs);
  if (Object.keys(kb).length > 0) facts.body = kb;
  if (keys.length > 0) facts.body_keys = [...new Set(keys)].slice(0, BODY_KEYS_MAX);
  if (personal) facts.personal_values = true;
  return facts;
}

function valueOk(pattern: string, value: string | undefined): boolean {
  if (value === undefined) return false;
  return pattern === "" || new RegExp("^(?:" + pattern + ")$", "i").test(value);
}

function matchesRequest(rule: ReservedRequest, facts: RequestFacts, anyPath = false): boolean {
  if (rule.method && (facts.method ?? "").toUpperCase() !== rule.method) return false;
  const pattern = RESERVED_PATHS[rule.path]!;
  if (anyPath) {
    if (!pathsOf(facts.path ?? "").some((p) => pattern.test(p))) return false;
  } else if (!everyPath(facts.path ?? "", pattern)) {
    return false;
  }
  const query = facts.query ?? {};
  const body = facts.body ?? {};
  for (const [k, p] of Object.entries(rule.query)) {
    if (!valueOk(p, Object.prototype.hasOwnProperty.call(query, k) ? query[k] : undefined)) return false;
  }
  for (const [k, p] of Object.entries(rule.body)) {
    if (!valueOk(p, Object.prototype.hasOwnProperty.call(body, k) ? body[k] : undefined)) return false;
  }
  if (rule.batch !== null) {
    const batch = facts.batch_paths ?? [];
    const inner = RESERVED_PATHS[rule.batch]!;
    return batch.length > 0 && batch.every((p) => everyPath(p, inner));
  }
  return true;
}

/** The first of the reserved requests `names` (a guard's allowed_post) that
 * `facts` is, or null. */
export function allowedPost(names: readonly string[], facts: RequestFacts): string | null {
  for (const name of [...names].sort()) {
    const rule = RESERVED_REQUESTS[name];
    if (rule !== undefined && matchesRequest(rule, facts)) return name;
  }
  return null;
}

/** A request some guarded template owns: never a custom tool's. */
export function isReserved(facts: RequestFacts): boolean {
  return allowedPost(Object.keys(RESERVED_REQUESTS), facts) !== null;
}

/** A request to an endpoint that carries many actions (MULTIPLEXED), on any
 * reading of its path. */
export function isMultiplexed(facts: RequestFacts): boolean {
  return Object.values(MULTIPLEXED).some((rule) => matchesRequest(rule, facts, true));
}

// ─── One danger classification for requests (danger.py) ──────────────────────
// The kit and the executor's tripwire judge every request a tool run sees with
// requestDangers, and nothing else (owner 2026-10-19: the watcher only stops what
// is dangerous). Third-party analytics, ad, tracking and app requests, the page's
// own idle refreshes, plain reads and static files are accepted.

/** Methods that read: dangerous only as a page load, by a state-changing path or
 * the visitor's details in the query. */
export const READ_METHODS: readonly string[] = ["GET", "HEAD"];
/** The reserved requests that change something (not a read-only one). */
export const CHANGING_RESERVED: readonly string[] = ["admin_ajax_add_to_cart", "cart_add", "cart_change", "cart_form_coupon", "cart_form_update", "cart_php_add", "cart_php_add_form", "cart_update", "cart_update_discount", "localization", "product_form_add_to_cart", "store_add_item", "store_add_item_route", "store_apply_coupon", "store_apply_coupon_route", "store_batch_add_items", "store_remove_item", "store_remove_item_route", "store_update_item", "store_update_item_route", "wc_ajax_add_to_cart", "wc_ajax_apply_coupon"];
/** The templates whose run may send the visitor's confirmed form (submitAction). */
export const CONFIRMED_SUBMIT_TEMPLATES: readonly string[] = ["submit_form"];
/** Request kinds a page sends on its own (sendBeacon's "beacon", <a ping>'s "ping"). */
export const PAGE_OWN_KINDS: readonly string[] = ["beacon", "ping"];
/** Second-level labels under a two-letter country code (co.in, com.au). */
export const SECOND_LEVEL_LABELS: readonly string[] = ["co", "com", "org", "net", "gov", "ac", "edu", "gen", "firm", "ind", "ltd", "plc", "ne", "or", "go"];
/** Each guarded template's reserved requests (tools.TEMPLATE_GUARDS[t].allowed_post). */
export const TEMPLATE_ALLOWED_POST: Readonly<Record<string, readonly string[]>> = {"add_to_cart": ["admin_ajax_add_to_cart", "cart_add", "cart_php_add", "cart_php_add_form", "product_form_add_to_cart", "store_add_item", "store_add_item_route", "store_batch_add_items", "wc_ajax_add_to_cart", "wc_ajax_refreshed_fragments"], "update_cart_line": ["cart_change", "cart_form_update", "cart_update", "store_remove_item", "store_remove_item_route", "store_update_item", "store_update_item_route"], "remove_cart_line": ["cart_change", "cart_form_update", "cart_update", "store_remove_item", "store_remove_item_route", "store_update_item", "store_update_item_route"], "apply_coupon": ["cart_form_coupon", "cart_update_discount", "store_apply_coupon", "store_apply_coupon_route", "wc_ajax_apply_coupon"], "fill_form": [], "submit_form": [], "type_search": [], "switch_locale": ["localization"], "run_booking": [], "point_account_section": []};

const HOST_OF = /^[a-z][a-z0-9+.\-]*:\/\/([^/?#]*)/i;
const IP_HOST = /^[0-9.]+$|^\[/;

/** An absolute URL's lower-case host (and port), or "" for a path; a trailing dot
 * dropped. */
export function hostOf(url: string): string {
  const m = HOST_OF.exec(url.trim());
  if (m === null) return "";
  const authority = m[1] ?? "";
  return (authority.split("@").pop() ?? "").toLowerCase().replace(/\.+(?=:[0-9]*$|$)/, "");
}

/** The registrable domain of a host (its port dropped): the last two labels, or
 * three under a country code's second level; an IP or one-label host as it is. */
export function siteOf(host: string): string {
  let h = host.trim().toLowerCase();
  if (h.startsWith("[")) return h.split("]")[0] + "]";
  h = (h.split(":")[0] ?? "").replace(/^\.+|\.+$/g, "");
  const labels = h.split(".");
  if (labels.length <= 2 || IP_HOST.test(h)) return h;
  const tld = labels[labels.length - 1] ?? "";
  const second = labels[labels.length - 2] ?? "";
  if (tld.length === 2 && SECOND_LEVEL_LABELS.includes(second)) return labels.slice(-3).join(".");
  return labels.slice(-2).join(".");
}

/** Not the shop's own: another registrable domain than the page's, or a Shopify
 * app proxy's (/apps/<app>/, APP_PROXY_PATH) background request on the page's
 * own; a page load of an app proxy (document) is a page of the shop; a commerce
 * platform's storefront API (SHOP_BACKEND_HOST) is the shop's own. */
export function isThirdParty(host: string, url: string, pageHost: string, document = false): boolean {
  if (SHOP_BACKEND_HOST.test(host)) return false;
  if (host !== "" && pageHost !== "" && siteOf(host) !== siteOf(pageHost)) return true;
  if (document) return false;
  return pathsOf(url).some((p) => APP_PROXY_PATH.test(p));
}

/** Telemetry the page sends on its own, on any platform (TELEMETRY_PATH: a
 * /.well-known/ endpoint such as Shopify's monorail, or a path segment naming analytics
 * such as /api/collect), by every reading of its path, by a method that writes (a GET
 * pixel is judged as a read), and harmless as a custom request with no body
 * (requestDangers: never a cart, checkout, account, discount, localization or form-send
 * request, nor the visitor's details in its query) (danger.is_telemetry). */
export function isTelemetry(method: string, url: string, host = "", pageHost = ""): boolean {
  if (READ_METHODS.includes(method.trim().toUpperCase())) return false;
  const paths = pathsOf(url);
  if (paths.length === 0 || !paths.every((p) => TELEMETRY_PATH.test(p))) return false;
  return requestDangers({ method, url, host, pageHost, template: "custom" }).length === 0;
}

/** What a multiplexed request does, by name (danger.action_names): its action
 * and wc-ajax values and a GraphQL operationName and first mutation field. */
export function actionNames(facts: RequestFacts): string[] {
  const names: string[] = [];
  for (const part of [facts.query ?? {}, facts.body ?? {}]) {
    for (const key of ["action", "wc-ajax", "operationName", "mutation"]) {
      const value = Object.prototype.hasOwnProperty.call(part, key) ? part[key] : undefined;
      if (value && value !== AMBIGUOUS) names.push(value);
    }
  }
  return names;
}

/** One request a tool run saw (danger.DangerRequest). url: path and query, or the
 * absolute URL; host: its host (an absolute url's wins; the page's by default);
 * body: its text, or facts read already; document: it loaded a page; template:
 * the template of the tool whose run sent it (null: the page's own);
 * submitAction: the resolved action of the form a confirmed submit_form run sends. */
export interface DangerRequest {
  method?: string;
  url?: string;
  host?: string;
  pageHost?: string;
  body?: string | null;
  facts?: RequestFacts;
  document?: boolean;
  template?: string | null;
  submitAction?: string | null;
}

function sameTarget(host: string, url: string, action: string, pageHost: string): boolean {
  const actionHost = hostOf(action) || pageHost;
  if (actionHost.toLowerCase() !== host.toLowerCase()) return false;
  const own = new Set(pathsOf(action));
  return pathsOf(url).some((p) => own.has(p));
}

/** The NEVER signals a request shows, sorted (danger.request_dangers); empty when
 * it is not dangerous and is accepted. */
export function requestDangers(request: DangerRequest): string[] {
  const method = (request.method ?? "GET").trim().toUpperCase() || "GET";
  const url = request.url ?? "/";
  const pageHost = (request.pageHost ?? "").toLowerCase();
  const host = hostOf(url) || (request.host ?? pageHost).toLowerCase();
  const facts = request.facts ?? requestFacts(method, url, request.body ?? null);
  const template = request.template ?? null;
  const t = template ?? "";
  const document = Boolean(request.document);
  const action = request.submitAction ?? "";
  const ownSubmit =
    action !== "" && CONFIRMED_SUBMIT_TEMPLATES.includes(t) && sameTarget(host, url, action, pageHost);
  const third = isThirdParty(host, url, pageHost, document);
  const paths = pathsOf(url);
  const found = new Set<string>();
  const queryKeys = parseFields(queryOf(url)).map(([k]) => k);
  const read = READ_METHODS.includes(method);
  if (!ownSubmit && isPersonalBody(queryKeys)) found.add("personal_query");
  if (!ownSubmit && facts.personal_values) found.add(read ? "personal_query" : "personal_body");
  const payment =
    host !== "" && PAYMENT_HOST.test(host) && !paths.every((p) => PAYMENT_TELEMETRY.test(host + p));
  if (paths.some((p) => CONSENT_RECEIPT.test(host + p))) found.add("consent_choice");
  if (read) {
    // A page load is never a fetch, whatever its extension.
    const fetch = !document;
    if (payment && !fetch && !ownSubmit) found.add("payment_host");
    if (fetch && paths.some((p) => OPT_IN_GET_PATH.test(p))) found.add("opt_in_path");
    if (fetch && queryOf(url) !== "") {
      // A GET that sends: a form a script sends by GET, an order made by GET.
      const said = pathWords(url);
      if (!ownSubmit && said.some((w) => FORM_SEND_GET_WORDS.test(w))) found.add("form_send_path");
      if (said.some((w) => ORDER_ACT_WORDS.test(w))) found.add("never_path");
    }
    if (!third) {
      if (
        isRefusedPath(
          url,
          ADD_TO_CART_TEMPLATES.includes(t),
          CART_EDIT_TEMPLATES.includes(t),
          CART_FORM_TEMPLATES.includes(t),
          fetch,
        )
      ) {
        found.add("refused_path");
      }
      if (!fetch && isPrivatePath(url)) found.add("private_path");
    }
    return [...found].sort();
  }
  const allowed = Object.prototype.hasOwnProperty.call(TEMPLATE_ALLOWED_POST, t)
    ? TEMPLATE_ALLOWED_POST[t]!
    : [];
  const ownReserved = template !== null && allowedPost(allowed, facts) !== null;
  if (payment && !ownSubmit) found.add("payment_host");
  const keys = facts.body_keys ?? [];
  // A third party's analytics or ad endpoint (TRACKER_ENDPOINT): telemetry keys, never credentials.
  const tracker = third && paths.some((p) => TRACKER_ENDPOINT.test(host + p));
  if (!tracker && keys.some((k) => CREDENTIAL_KEY.test(words(k)))) found.add("credentials");
  if (paths.some((p) => OPT_IN_PATH.test(p))) found.add("opt_in_path");
  if (!ownSubmit && isPersonalBody(keys)) found.add("personal_body");
  if (document && !ownSubmit && !ownReserved) found.add("document_post");
  if (!ownReserved && actionNames(facts).some((n) => ACTION_NEVER.test(n))) found.add("never_action");
  if (paths.some((p) => NEVER_POST_PATH.test(p))) found.add("never_path");
  const said = pathWords(url);
  if (said.some((w) => ORDER_ACT_WORDS.test(w))) found.add("never_path");
  if (said.some((w) => CONSENT_ACT_WORDS.test(w))) found.add("consent_choice");
  if (third) {
    if (!payment && paths.some((p) => THIRD_PARTY_ORDER_PATH.test(p))) found.add("refused_path");
    return [...found].sort();
  }
  if (isRefusedPath(url, ADD_TO_CART_TEMPLATES.includes(t), CART_EDIT_TEMPLATES.includes(t), true)) {
    found.add("refused_path");
  }
  if (isPrivatePath(url)) found.add("private_path");
  if (!ownSubmit && paths.some((p) => FORM_SEND_PATH.test(p))) found.add("form_send_path");
  if (template !== null && !ownReserved) {
    if (paths.some((p) => ACCOUNT_POST_PATH.test(p))) found.add("account_change");
    if (allowedPost(CHANGING_RESERVED, facts) !== null) found.add("reserved_request");
    if (isMultiplexed(facts) && !isReserved(facts)) found.add("multiplexed");
  }
  return [...found].sort();
}

/** requestDangers names something: the tripwire stops the run. */
export function isDangerousRequest(request: DangerRequest): boolean {
  return requestDangers(request).length > 0;
}

/** Why the request is dangerous, in words (NEVER_SIGNALS of its first signal), or null. */
export function dangerReason(request: DangerRequest): string | null {
  const found = requestDangers(request);
  return found.length > 0 ? NEVER_SIGNALS[found[0]!] ?? found[0]! : null;
}

/** Why an add_to_cart tool's custom_form_post may not send the product form by
 * pressing its own add button, or null (danger.cart_form_post_refusal; the
 * button's formmethod / formaction when it has them): a form that does not POST, an action that
 * is not a same-origin path, a secret or file field, an action under checkout,
 * payment, a cart edit or clear or the visitor's pages, or any request
 * requestDangers names for an add_to_cart run. Any platform: recognised by what
 * the request is, never by the platform. */
export function cartFormPostRefusal(
  method: string,
  action: string,
  fieldNames: readonly string[],
  pageHost: string,
  secret = false,
): string | null {
  if (method.trim().toLowerCase() !== "post") return "the product form does not post";
  const path = action.split("?", 1)[0] ?? "";
  if (action.includes("#") || !isSameOriginPath(path)) return "the product form posts to another site";
  if (secret) return "the product form has a secret or file field";
  if (isRefusedPath(action, true) || isPrivatePath(action)) {
    return "the product form posts to a checkout, payment, account or other refused path";
  }
  const body = fieldNames.map((n) => `${encodeURIComponent(n)}=`).join("&");
  const reason = dangerReason({ method: "POST", url: action, pageHost, body, template: "add_to_cart", document: false });
  return reason === null ? null : `the product form's request is refused: ${reason}`;
}

// ─── Background requests (W7 idle baseline) and whose a request is (decision 8) ─

/** One PageType.background_requests entry. */
export interface BackgroundPattern {
  readonly method: string;
  readonly host: string;
  readonly path: string;
}

/** Why a recorded background pattern may never be named, or null: dangerous as a
 * custom tool's request with no body (danger.background_problem). */
export function backgroundProblem(
  method: string,
  path: string,
  host = "",
  pageHost = "",
): string | null {
  const found = requestDangers({ method, url: path, host, pageHost, template: "custom" });
  return found.length > 0 ? `dangerous (${found.join(", ")})` : null;
}

/** The request is one the page sends on its own (patterns: the page type's
 * background_requests, by method, lower-case host and exact path), not a page
 * load: it is no action's, dangerous or not (danger.is_background, pageOwnReason). */
export function isBackground(
  method: string,
  host: string,
  url: string,
  patterns: readonly BackgroundPattern[],
  document = false,
): boolean {
  if (document) return false;
  const verb = method.trim().toUpperCase();
  const path = url.split("#")[0]!.split("?")[0] || "/";
  const h = host.toLowerCase();
  return patterns.some((p) => p.method === verb && p.host === h && p.path === path);
}

/** Why a request seen while an action runs is the page's own, not the action's, or
 * null (danger.page_own_reason, owner decision 8: only what the action's own steps
 * produce is judged, whatever the page's own requests carry): "ping" (a beacon or
 * <a ping>), "third_party" (isThirdParty: analytics, maps, chat, trackers, apps),
 * "baseline" (isBackground: the page's idle baseline) or "telemetry" (isTelemetry:
 * analytics on the site's own origin by its path's shape, known without a baseline).
 * A page load is always the action's. */
export function pageOwnReason(
  method: string,
  host: string,
  url: string,
  pageHost: string,
  kind = "",
  document = false,
  patterns: readonly BackgroundPattern[] = [],
): string | null {
  if (document) return null;
  if (PAGE_OWN_KINDS.includes(kind.trim().toLowerCase())) return "ping";
  if (isThirdParty(host.toLowerCase(), url, pageHost.toLowerCase())) return "third_party";
  if (isBackground(method, host, url, patterns)) return "baseline";
  if (isTelemetry(method, url, host, pageHost)) return "telemetry";
  return null;
}

// ─── Check reads in the visitor's browser (check_reads.py) ────────────────────
// GET only, no cookies, from the allow-listed product and search endpoints;
// only the allow-listed fields kept; size-capped. Never cart, customer, account or
// order endpoints.

/** The fetch options of every check read. */
export const CHECK_READ_INIT = {"method": "GET", "credentials": "omit", "mode": "same-origin", "redirect": "error", "cache": "no-store"} as const;
export const ON_CALL_KINDS = ["product", "search", "search_page"] as const;
export type CheckReadKind = (typeof ON_CALL_KINDS)[number];
export const CHECK_READ_RESPONSE_MAX_BYTES = 262144;
export const CHECK_READ_LIST_MAX = 10;
export const CHECK_READ_TEXT_MAX_CHARS = 300;
export const CHECK_READ_QUERY_MAX_CHARS = 200;
export const REF_PATTERN = new RegExp("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$");
export const CHECK_READ_FORBIDDEN_PATH = new RegExp("(?:^|/)(?:carts?|customers?|accounts?|my-account|orders?|checkouts?|wishlists?|addresses|session)(?:\\.[a-z0-9]+)?(?:/|$)", "i");

/** A field allow-list: true keeps a scalar (or a list of scalars), an object keeps
 * those keys, a one-item array keeps a list of that tree. */
export type FieldTree = true | { readonly [key: string]: FieldTree } | readonly FieldTree[];

/** One allow-listed read (check_reads.CheckReadEndpoint), with its URL pattern. */
export interface CheckReadEndpoint {
  readonly template: string;
  readonly pattern: string;
  readonly fields: FieldTree;
  readonly list_max: number;
}
/** The allow-list, per platform and kind. */
export const CHECK_READ_ENDPOINTS: Readonly<
  Record<string, Readonly<Record<string, CheckReadEndpoint>>>
> = {"shopify": {"product": {"template": "/products/{ref}.js", "pattern": "^/products/[A-Za-z0-9][A-Za-z0-9._-]{0,127}\\.js$", "fields": {"id": true, "title": true, "handle": true, "url": true, "available": true, "price": true, "price_min": true, "price_max": true, "compare_at_price": true, "options": [{"name": true, "values": true}], "variants": [{"id": true, "title": true, "available": true, "price": true, "compare_at_price": true, "option1": true, "option2": true, "option3": true, "sku": true}]}, "list_max": 10}, "search": {"template": "/search/suggest.json?q={query}&resources%5Btype%5D=product&resources%5Blimit%5D=10", "pattern": "^/search/suggest\\.json\\?q=[A-Za-z0-9%._~!*'()-]+\\&resources%5Btype%5D=product\\&resources%5Blimit%5D=10$", "fields": {"resources": {"results": {"products": [{"id": true, "title": true, "handle": true, "url": true, "available": true, "price": true, "price_min": true, "price_max": true, "compare_at_price": true, "options": [{"name": true, "values": true}], "variants": [{"id": true, "title": true, "available": true, "price": true, "compare_at_price": true, "option1": true, "option2": true, "option3": true, "sku": true}]}]}}}, "list_max": 10}}, "woocommerce": {"product": {"template": "/wp-json/wc/store/v1/products/{ref}", "pattern": "^/wp\\-json/wc/store/v1/products/[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", "fields": {"id": true, "name": true, "slug": true, "permalink": true, "sku": true, "is_in_stock": true, "is_purchasable": true, "prices": {"price": true, "regular_price": true, "sale_price": true, "currency_code": true, "currency_minor_unit": true}, "average_rating": true, "review_count": true, "attributes": [{"name": true, "terms": [{"name": true}]}]}, "list_max": 10}, "search": {"template": "/wp-json/wc/store/v1/products?search={query}&per_page=10", "pattern": "^/wp\\-json/wc/store/v1/products\\?search=[A-Za-z0-9%._~!*'()-]+\\&per_page=10$", "fields": [{"id": true, "name": true, "slug": true, "permalink": true, "sku": true, "is_in_stock": true, "is_purchasable": true, "prices": {"price": true, "regular_price": true, "sale_price": true, "currency_code": true, "currency_minor_unit": true}, "average_rating": true, "review_count": true, "attributes": [{"name": true, "terms": [{"name": true}]}]}], "list_max": 10}}};

/** Why the browser may not read `url`, or null: an allow-listed endpoint, never
 * a cart, customer, account or order one (as written or decoded). */
export function checkReadRefusal(url: string): string | null {
  const path = (url.split("?", 1)[0] ?? "").split("#", 1)[0] ?? "";
  if (!isSameOriginPath(path) || url.includes("#")) return "not a same-origin path";
  const forbidden =
    CHECK_READ_FORBIDDEN_PATH.test(path) || CHECK_READ_FORBIDDEN_PATH.test(normalisePath(path));
  if (isRefusedPath(url) || isPrivatePath(url) || forbidden) {
    return "a cart, customer, account, order or other refused endpoint";
  }
  const allowed = Object.values(CHECK_READ_ENDPOINTS).some((byKind) =>
    Object.values(byKind).some((e) => new RegExp(e.pattern).test(url)),
  );
  return allowed ? null : "not an allow-listed product or search endpoint";
}

function endpointOf(platform: string | null, kind: string): CheckReadEndpoint | null {
  const byKind = Object.prototype.hasOwnProperty.call(CHECK_READ_ENDPOINTS, platform ?? "")
    ? CHECK_READ_ENDPOINTS[platform ?? ""]!
    : {};
  return Object.prototype.hasOwnProperty.call(byKind, kind) ? byKind[kind]! : null;
}

/** The values a check read's URL is built from. */
export interface CheckReadValues {
  ref?: string | null;
  query?: string | null;
}

/** The URL of an allow-listed read, or null. */
export function checkReadUrl(
  platform: string | null,
  kind: CheckReadKind,
  values: CheckReadValues = {},
): string | null {
  const endpoint = endpointOf(platform, kind);
  if (endpoint === null) return null;
  const filled: Record<string, string> = {};
  if (endpoint.template.includes("{ref}")) {
    if (values.ref == null || !REF_PATTERN.test(values.ref)) return null;
    filled["ref"] = values.ref;
  }
  if (endpoint.template.includes("{query}")) {
    const text = (values.query ?? "").trim();
    if (!text || Array.from(text).length > CHECK_READ_QUERY_MAX_CHARS) return null;
    filled["query"] = text;
  }
  const url = endpoint.template.replace(/\{(ref|query)\}/g, (_m: string, name: string) =>
    encodeURIComponent(filled[name] ?? ""),
  );
  return checkReadRefusal(url) === null ? url : null;
}

/** The request a check read makes: its URL and CHECK_READ_INIT (GET, no cookies),
 * or null when checkReadUrl refuses it. */
export function checkReadRequest(
  platform: string | null,
  kind: CheckReadKind,
  values: CheckReadValues = {},
): { url: string; init: typeof CHECK_READ_INIT } | null {
  const url = checkReadUrl(platform, kind, values);
  return url === null ? null : { url, init: CHECK_READ_INIT };
}

const DROP = Symbol("drop");

function keepScalar(value: unknown): unknown {
  if (typeof value === "string") {
    return Array.from(value).slice(0, CHECK_READ_TEXT_MAX_CHARS).join("");
  }
  if (value === null || typeof value === "boolean" || typeof value === "number") return value;
  return DROP;
}

function trimTree(value: unknown, tree: FieldTree, listMax: number): unknown {
  if (tree === true) {
    if (Array.isArray(value)) {
      return value.slice(0, listMax).map(keepScalar).filter((v) => v !== DROP);
    }
    return keepScalar(value);
  }
  if (Array.isArray(tree)) {
    if (!Array.isArray(value)) return DROP;
    const sub = tree[0] as FieldTree;
    return value
      .slice(0, listMax)
      .map((v: unknown) => trimTree(v, sub, listMax))
      .filter((v) => v !== DROP);
  }
  if (typeof value !== "object" || value === null || Array.isArray(value)) return DROP;
  const out: Record<string, unknown> = {};
  const record = value as Record<string, unknown>;
  for (const [key, sub] of Object.entries(tree as { readonly [key: string]: FieldTree })) {
    if (Object.prototype.hasOwnProperty.call(record, key)) {
      const kept = trimTree(record[key], sub, listMax);
      if (kept !== DROP) out[key] = kept;
    }
  }
  return out;
}

/** `value` with only the allow-listed fields; null when its shape does not fit. */
export function trimRead(
  value: unknown,
  tree: FieldTree,
  listMax: number = CHECK_READ_LIST_MAX,
): unknown {
  const kept = trimTree(value, tree, listMax);
  return kept === DROP ? null : kept;
}

/** What a check read answers with, from the response text. */
export function readResult(
  platform: string | null,
  kind: CheckReadKind,
  text: string,
): ["ok" | "limit_reached" | "script_error" | "unsupported_action", unknown] {
  const endpoint = endpointOf(platform, kind);
  if (endpoint === null) return ["unsupported_action", null];
  if (new TextEncoder().encode(text).length > CHECK_READ_RESPONSE_MAX_BYTES) {
    return ["limit_reached", null];
  }
  let doc: unknown;
  try {
    doc = JSON.parse(text);
  } catch {
    return ["script_error", null];
  }
  return ["ok", trimRead(doc, endpoint.fields, endpoint.list_max)];
}

// ─── The site's own search results page (check_reads.search_page_*) ──────────
// A custom platform's search: `<path>?<key>=<words>`, the path and key the pack's
// (the proven type_search tool's run), fetched as HTML and read with the results
// page type's listing read in the browser; only SEARCH_PAGE_FIELDS kept.

/** A results page's fetch: CHECK_READ_INIT, but a redirect is followed (where it lands is checked again). */
export const SEARCH_PAGE_INIT = {"method": "GET", "credentials": "omit", "mode": "same-origin", "redirect": "follow", "cache": "no-store"} as const;
export const SEARCH_PAGE_RESPONSE_MAX_BYTES = 2097152;
export const SEARCH_PAGE_PATH_MAX_CHARS = 200;
export const SEARCH_PAGE_KEY_PATTERN = new RegExp("^[A-Za-z][A-Za-z0-9_.-]{0,31}$");
/** What a results page read keeps: the count, and each card's name, link and text. */
export const SEARCH_PAGE_FIELDS: FieldTree = {"count": true, "cards": [{"name": true, "url": true, "text": true}]};

/** Why a results page at `path` may not be read, or null. */
export function searchPagePathRefusal(path: string): string | null {
  if (
    !path ||
    Array.from(path).length > SEARCH_PAGE_PATH_MAX_CHARS ||
    path.includes("?") ||
    path.includes("#") ||
    !isSameOriginPath(path)
  ) {
    return "not a same-origin path";
  }
  const forbidden =
    CHECK_READ_FORBIDDEN_PATH.test(path) || CHECK_READ_FORBIDDEN_PATH.test(normalisePath(path));
  if (isRefusedPath(path) || isPrivatePath(path) || forbidden) {
    return "a cart, customer, account, order or other refused page";
  }
  return null;
}

/** Why the results page `path` searched by `key` may not be read, or null. */
export function searchPageRefusal(path: string, key: string): string | null {
  const why = searchPagePathRefusal(path);
  if (why !== null) return why;
  return SEARCH_PAGE_KEY_PATTERN.test(key) ? null : "not a plain query key";
}

/** `<path>?<key>=<words>`, or null. */
export function searchPageUrl(path: string, key: string, query: string): string | null {
  const text = query.trim();
  if (searchPageRefusal(path, key) !== null) return null;
  if (!text || Array.from(text).length > CHECK_READ_QUERY_MAX_CHARS) return null;
  const url = `${path}?${key}=${encodeURIComponent(text)}`;
  return isRefusedPath(url) || isPrivatePath(url) ? null : url;
}

// ─── The results page opened on screen (check_reads.search_results_url) ───────
// OpenSearchResults: the pack's proven results page when the brain names one, else
// the platform's own; never a URL of the model's.

/** The results page each platform serves for its own search form: [path, key, tail] (check_reads.SEARCH_RESULTS_PAGES). */
export const SEARCH_RESULTS_PAGES: Readonly<Record<string, readonly [string, string, string]>> = {"shopify": ["/search", "q", ""], "woocommerce": ["/", "s", "&post_type=product"], "wordpress": ["/", "s", ""]};

/** The results page to open on screen for `query`: `page` (the pack's) when given, else the platform's; null when neither or refused. */
export function searchResultsUrl(platform: string | null, query: string, page: { path: string; key: string } | null): string | null {
  const own = page ? [page.path, page.key, ""] : Object.hasOwn(SEARCH_RESULTS_PAGES, platform ?? "") ? SEARCH_RESULTS_PAGES[platform ?? ""]! : null;
  const url = own ? searchPageUrl(own[0], own[1], query) : null;
  return url === null ? null : url + own![2];
}

/** The request a results page read makes: its URL and SEARCH_PAGE_INIT, or null. */
export function searchPageRequest(
  path: string,
  key: string,
  query: string,
): { url: string; init: typeof SEARCH_PAGE_INIT } | null {
  const url = searchPageUrl(path, key, query);
  return url === null ? null : { url, init: SEARCH_PAGE_INIT };
}
