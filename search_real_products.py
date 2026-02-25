# search_real_products.py
import iop
import sys
import json
import os
import requests
import hashlib
import urllib.parse
import time
import hmac

# --- Load Configuration from JSON ---
def load_config():
    """Load configuration from config.json file."""
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: Configuration file not found at {config_path}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in configuration file: {e}")
        sys.exit(1)

config = load_config()

# --- AliExpress API Configuration ---
APP_KEY = config['api']['app_key']
APP_SECRET = config['api']['app_secret']
REDIRECT_URI = config['api']['redirect_uri']
AUTHORIZATION_CODE = config['api']['authorization_code']  # Insert new one if ACCESS_TOKEN expires
ACCESS_TOKEN = config['api']['access_token']
REFRESH_TOKEN = config['api']['refresh_token']

# --- Search Settings ---
MAX_PRICE = config['search']['max_price']
REAL_PRODUCTS = config['search']['real_products']

SHIP_TO_COUNTRY = config['locale']['ship_to_country']
TARGET_CURRENCY = config['locale']['target_currency']
TARGET_LANGUAGE = config['locale']['target_language']
REMOVE_PERSONAL_BENEFIT = config['locale']['remove_personal_benefit']

# --- IopClient Initialization ---
client = iop.IopClient('https://api-sg.aliexpress.com/sync', APP_KEY, APP_SECRET)

# --- Helper Functions ---
def safe_str(value, max_length=None):
    try:
        if value is None:
            return 'N/A'
        str_value = str(value)
        if max_length and len(str_value) > max_length:
            return str_value[:max_length] + '...'
        return str_value
    except Exception:
        return 'N/A'

def extract_price_value(price_str):
    try:
        if price_str and price_str != 'N/A':
            price_clean = str(price_str).replace('USD', '').replace('$', '').strip()
            return float(price_clean)
        return 0
    except (ValueError, TypeError):
        return 0

def refresh_access_token():
    print("Refreshing Access Token via Refresh Token...")
    TOKEN_API_PATH = '/auth/token/refresh'
    TOKEN_BASE_URL = 'https://api-sg.aliexpress.com/rest'
    params = {
        'app_key': APP_KEY,
        'timestamp': str(int(time.time() * 1000)),
        'sign_method': 'sha256',
        'refresh_token': REFRESH_TOKEN,
    }
    sorted_params = sorted(params.items(), key=lambda item: item[0])
    param_string = TOKEN_API_PATH + ''.join([f'{k}{v}' for k, v in sorted_params])
    sign = hmac.new(APP_SECRET.encode('utf-8'), param_string.encode('utf-8'), hashlib.sha256).hexdigest().upper()
    params['sign'] = sign
    query_string = urllib.parse.urlencode(params)
    full_url = f'{TOKEN_BASE_URL}{TOKEN_API_PATH}?{query_string}'
    try:
        response = requests.get(full_url)
        token_info = response.json()
        new_token = token_info.get('access_token')
        if new_token:
            print(f" New Access Token: {new_token}")
            print(f"   Save it to ACCESS_TOKEN in the script!")
            return new_token
        else:
            print(f" Failed to refresh token: {token_info}")
            return None
    except Exception as e:
        print(f" Token refresh error: {e}")
        return None

def get_token_from_code():
    print("Getting Access Token from Authorization Code...")
    TOKEN_API_PATH = '/auth/token/create'
    TOKEN_BASE_URL = 'https://api-sg.aliexpress.com/rest'
    params = {
        'app_key': APP_KEY,
        'timestamp': str(int(time.time() * 1000)),
        'sign_method': 'sha256',
        'code': AUTHORIZATION_CODE,
        'redirect_uri': REDIRECT_URI
    }
    sorted_params = sorted(params.items(), key=lambda item: item[0])
    param_string = TOKEN_API_PATH + ''.join([f'{k}{v}' for k, v in sorted_params])
    sign = hmac.new(APP_SECRET.encode('utf-8'), param_string.encode('utf-8'), hashlib.sha256).hexdigest().upper()
    params['sign'] = sign
    query_string = urllib.parse.urlencode(params)
    full_url = f'{TOKEN_BASE_URL}{TOKEN_API_PATH}?{query_string}'
    try:
        response = requests.get(full_url)
        response.raise_for_status()
        token_info = response.json()
        new_token = token_info.get('access_token')
        if new_token:
            print(f" Access Token: {new_token}")
            print(f"   Refresh Token: {token_info.get('refresh_token')}")
            print(f"   Expires In: {token_info.get('expires_in')} sec")
            return new_token
        else:
            print(f" Token not received: {token_info}")
            sys.exit()
    except Exception as e:
        print(f" Error: {e}")
        sys.exit()

# --- Token Logic ---
active_token = ACCESS_TOKEN

if not active_token:
    if REFRESH_TOKEN:
        active_token = refresh_access_token()
    if not active_token and AUTHORIZATION_CODE:
        active_token = get_token_from_code()
    if not active_token:
        print("\n No valid token!")
        print(f"Go to authorize: https://api-sg.aliexpress.com/oauth/authorize?response_type=code&force_auth=true&redirect_uri={REDIRECT_URI}&client_id={APP_KEY}")
        sys.exit()

print(f"\n Searching for products with price less than {MAX_PRICE} USD")
print(f"Checking {len(REAL_PRODUCTS)} products")

# --- Search Products ---
all_products = []
successful_products = 0
results_file = os.path.join(os.path.dirname(__file__), 'search_results.md')

for product_id in REAL_PRODUCTS:
    print(f"\n{'='*70}")
    print(f" Checking product: {product_id}")

    request = iop.IopRequest('aliexpress.ds.product.get')
    request.add_api_param('product_id', str(product_id))
    request.add_api_param('ship_to_country', SHIP_TO_COUNTRY)
    request.add_api_param('target_currency', TARGET_CURRENCY)
    request.add_api_param('target_language', TARGET_LANGUAGE)
    request.add_api_param('remove_personal_benefit', REMOVE_PERSONAL_BENEFIT)

    try:
        response_from_client = client.execute(request, active_token)
        response_body = response_from_client.body

        # === DEBUG ===
        #print(f"\n    DEBUG - Full API response:")
        #print(json.dumps(response_body, indent=2, ensure_ascii=False)[:3000])
        #print(f"    DEBUG END ===\n")
        # === END DEBUG ===

        if response_body.get('aliexpress_ds_product_get_response') and \
           response_body['aliexpress_ds_product_get_response'].get('result'):

            product_info = response_body['aliexpress_ds_product_get_response']['result']
            item_base_info = product_info.get('ae_item_base_info_dto', {})

            product_title    = item_base_info.get('subject', 'N/A')
            category_id      = item_base_info.get('category_id', 'N/A')
            sales_count      = item_base_info.get('sales_count', 'N/A')
            avg_rating       = item_base_info.get('avg_evaluation_rating', 'N/A')
            review_count     = item_base_info.get('evaluation_count', 'N/A')
            product_status   = item_base_info.get('product_status_type', 'N/A')

            print(f"    Title:       {safe_str(product_title, 70)}")
            print(f"    Category:    {category_id}")
            print(f"    Sales:       {sales_count}")
            print(f"    Rating:      {avg_rating}/5 ({review_count} reviews)")
            print(f"    Status:      {product_status}")

            # === SPECIFICATIONS ===
            item_props = product_info.get('ae_item_properties', {}).get('ae_item_property', [])
            if item_props:
                print(f"\n    SPECIFICATIONS:")
                print(f"    {'─'*55}")
                for prop in item_props:
                    name  = prop.get('attr_name', 'N/A')
                    value = prop.get('attr_value', 'N/A')
                    print(f"    {name:<30} {value}")
                print(f"    {'─'*55}")

            # === SKU ===
            sku_info_data = product_info.get('ae_item_sku_info_dtos', {})
            sku_info_list = []
            if isinstance(sku_info_data, dict):
                sku_info_list = sku_info_data.get('ae_item_sku_info_d_t_o', [])
            elif isinstance(sku_info_data, list):
                sku_info_list = sku_info_data

            print(f"\n    SKU variants: {len(sku_info_list)}")

            if sku_info_list and isinstance(sku_info_list, list):
                best_sku     = None
                best_price   = None
                total_stock  = 0
                available_skus = 0
                all_sku_details = []

                for sku in sku_info_list:
                    offer_price = sku.get('offer_sale_price', 'N/A')
                    sku_price   = sku.get('sku_price', 'N/A')
                    stock       = int(sku.get('sku_available_stock', 0) or 0)
                    total_stock += stock
                    price_value = extract_price_value(offer_price if offer_price != 'N/A' else sku_price)

                    # Parse SKU attributes
                    attrs = {}
                    props = sku.get('ae_sku_property_dtos', {}).get('ae_sku_property_d_t_o', [])
                    for prop in props:
                        name    = prop.get('sku_property_name', '')
                        value   = prop.get('sku_property_value', '')
                        display = prop.get('property_value_definition_name', value)
                        attrs[name] = display or value

                    color  = attrs.get('Color', 'N/A')
                    length = attrs.get('Length', 'N/A')
                    status = '' if stock > 0 else ''

                    all_sku_details.append({
                        'sku_id': sku.get('sku_id'),
                        'color': color,
                        'length': length,
                        'price': price_value,
                        'stock': stock,
                        'status': status,
                        'attrs': attrs
                    })

                    if stock > 0:
                        available_skus += 1
                        if best_price is None or price_value < best_price:
                            best_price = price_value
                            best_sku = sku

                # SKU Table
                print(f"\n    {'─'*65}")
                print(f"    {'SKU ID':<22} {'Color':<10} {'Length':<10} {'Price':>8} {'Stock':>6}  Status")
                print(f"    {'─'*65}")
                for s in all_sku_details:
                    print(f"    {str(s['sku_id']):<22} {s['color']:<10} {s['length']:<10} {s['price']:>7.2f}$ {s['stock']:>5}  {s['status']}")
                print(f"    {'─'*65}")
                print(f"    Total SKU: {len(sku_info_list)} | Available: {available_skus} | Total stock: {total_stock}")

                if best_sku and best_price:
                    print(f"    Best price (in stock): {best_price:.2f} {TARGET_CURRENCY}")
                else:
                    sku         = sku_info_list[0]
                    offer_price = sku.get('offer_sale_price', 'N/A')
                    sku_p       = sku.get('sku_price', 'N/A')
                    best_price  = extract_price_value(offer_price if offer_price != 'N/A' else sku_p)
                    best_sku    = sku
                    print(f"    Price (out of stock): {best_price:.2f} {TARGET_CURRENCY}")
                    print(f"     All SKUs are out of stock!")

                if best_price and best_price < MAX_PRICE:
                    print(f"     MATCHES by price!")
                    successful_products += 1
                    all_products.append({
                        'product_id':    product_id,
                        'title':         product_title,
                        'price':         best_price,
                        'category_id':   category_id,
                        'sales_count':   sales_count,
                        'avg_rating':    avg_rating,
                        'review_count':  review_count,
                        'total_stock':   total_stock,
                        'available_skus': available_skus,
                        'total_skus':    len(sku_info_list),
                        'sku_details':   all_sku_details,
                        'specs':         item_props,
                    })
                else:
                    print(f"     Does not match price: {best_price:.2f} >= {MAX_PRICE}")
            else:
                print(f"     SKU information not available")

        else:
            print(f"     Error getting product")
            error_response = response_body.get('error_response', {})
            if error_response:
                code = error_response.get('code', '')
                msg  = error_response.get('msg', '')
                print(f"     Error code: {code}")
                print(f"     Message:     {msg}")
                if 'Token' in str(msg) or 'token' in str(msg):
                    print(f"\n  Token expired!")
                    print(f"     Authorization link:")
                    print(f"     https://api-sg.aliexpress.com/oauth/authorize?response_type=code&force_auth=true&redirect_uri={REDIRECT_URI}&client_id={APP_KEY}")

    except Exception as e:
        print(f"     Exception: {e}")

# --- Display Results ---
print(f"\n{'='*70}")
print(f"SEARCH RESULTS (price < {MAX_PRICE} USD)")
print(f"{'='*70}")
print(f"Checked: {len(REAL_PRODUCTS)} | Matches: {successful_products}")

if all_products:
    all_products.sort(key=lambda x: x['price'])

    for i, product in enumerate(all_products, 1):
        stock_status = " In stock" if product['total_stock'] > 0 else "  Out of stock"
        print(f"\n{'─'*70}")
        print(f"  {i}. {safe_str(product['title'], 70)}")
        print(f"     Best price:     {product['price']:.2f} {TARGET_CURRENCY}")
        print(f"     Rating:         {product['avg_rating']}/5 ({product['review_count']} reviews)")
        print(f"     Sales:          {product['sales_count']}")
        print(f"     {stock_status} (SKU: {product['available_skus']}/{product['total_skus']})")
        print(f"     https://www.aliexpress.com/item/{product['product_id']}.html")
        print(f"     https://www.aliexpress.com/category/{product['category_id']}/")

        # Specifications in results
        if product['specs']:
            print(f"\n     Specifications:")
            for prop in product['specs']:
                name  = prop.get('attr_name', '')
                value = prop.get('attr_value', '')
                print(f"          {name:<28} {value}")

        # In-stock variants
        available = [s for s in product['sku_details'] if s['stock'] > 0]
        if available:
            print(f"\n     In-stock variants:")
            for s in available:
                print(f"          • {s['color']} / {s['length']} — {s['price']:.2f}$ (stock: {s['stock']})")

    prices = [p['price'] for p in all_products]
    print(f"\n{'─'*70}")
    print(f" Prices: min {min(prices):.2f} | max {max(prices):.2f} | average {sum(prices)/len(prices):.2f} USD")

else:
    print(f"\n No products found with price < {MAX_PRICE} USD")
    print(f"    Try: increase MAX_PRICE or add other Product IDs")

# --- Save Results to File ---
def save_results():
    """Save search results to Markdown file (LLM-friendly format)."""
    lines = []
    lines.append(f"# Search Results\n")
    lines.append(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Max Price:** {MAX_PRICE} {TARGET_CURRENCY} | **Checked:** {len(REAL_PRODUCTS)} | **Found:** {successful_products}\n")
    lines.append("---\n")

    if all_products:
        all_products.sort(key=lambda x: x['price'])

        for i, p in enumerate(all_products, 1):
            lines.append(f"## {i}. {safe_str(p['title'], 60)}")
            lines.append(f"- **Price:** {p['price']:.2f} {TARGET_CURRENCY}")
            lines.append(f"- **Rating:** {p['avg_rating']}/5 ({p['review_count']} reviews)")
            lines.append(f"- **Sales:** {p['sales_count']}")
            lines.append(f"- **Stock:** {p['total_stock']} ({p['available_skus']}/{p['total_skus']} SKUs)")
            lines.append(f"- **Links:** [Product](https://www.aliexpress.com/item/{p['product_id']}.html) | [Category](https://www.aliexpress.com/category/{p['category_id']}/)")

            if p['specs']:
                lines.append(f"\n**Specs:**")
                for spec in p['specs'][:8]:
                    lines.append(f"- {spec.get('attr_name', '')}: {spec.get('attr_value', '')}")

            available = [s for s in p['sku_details'] if s.get('stock', 0) > 0]
            if available:
                lines.append(f"\n**In-stock SKUs:**")
                for s in available[:10]:
                    # Build a robust attributes string from available sku attrs
                    sku_attrs = s.get('attrs') or {}
                    attr_parts = []
                    for k, v in sku_attrs.items():
                        if v and str(v).strip() and str(v) != 'N/A':
                            attr_parts.append(str(v))
                    attr_text = ' / '.join(attr_parts) if attr_parts else ''
                    sku_id = s.get('sku_id') or ''
                    price = s.get('price') or 0.0
                    stock = s.get('stock') or 0
                    if attr_text:
                        lines.append(f"- SKU {sku_id}: {attr_text} — {price:.2f}$ ({stock} pcs)")
                    else:
                        lines.append(f"- SKU {sku_id}: {price:.2f}$ ({stock} pcs)")

            lines.append("\n---\n")

        prices = [p['price'] for p in all_products]
        lines.append(f"## Summary")
        lines.append(f"- **Min Price:** {min(prices):.2f} {TARGET_CURRENCY}")
        lines.append(f"- **Max Price:** {max(prices):.2f} {TARGET_CURRENCY}")
        lines.append(f"- **Avg Price:** {sum(prices)/len(prices):.2f} {TARGET_CURRENCY}")
    else:
        lines.append(f"No products found under {MAX_PRICE} {TARGET_CURRENCY}")

    try:
        with open(results_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print(f"\n Results saved to: {results_file}")
    except Exception as e:
        print(f"\n Error saving results: {e}")

save_results()
