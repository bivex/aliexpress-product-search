# 🛒 AliExpress Product Search & Scraper

Python tool for extracting product data from AliExpress via API. This tool helps you search for products, extract product IDs from Wholesale pages, and retrieve comprehensive product information.

## 📋 Prerequisites

- Python 3.7+
- AliExpress API credentials (app_key, app_secret)
- OAuth access token
- [AliExpress Open Platform](https://open.aliexpress.com/) account

## 🚀 Step-by-Step Setup

### Step 1: Get AliExpress API Credentials

1. Go to [AliExpress Open Platform](https://open.aliexpress.com/)
2. Sign up / Log in with your AliExpress account
3. Navigate to **Console** → **Application Management**
4. Click **Create Application**
5. Fill in the required information:
   - **Application Name**: Choose a name for your app
   - **Application Type**: Select "Web App"
   - **Callback URL**: Enter your redirect URI (e.g., `https://yoursite/api/aliexpress-callback`)
6. Submit and wait for approval
7. After approval, you'll receive:
   - `app_key` (Application Key)
   - `app_secret` (Application Secret)

### Step 2: Configure OAuth Authorization

1. In your application settings, configure the **Redirect URI**
2. Build the authorization URL:

```bash
https://open.aliexpress.com/oauth/authorize?client_id={app_key}&redirect_uri={redirect_uri}&response_type=code&state=your_state
```

3. Visit the authorization URL in your browser
4. Log in and authorize the application
5. You'll be redirected to your redirect URI with an authorization code
6. Copy the `authorization_code` from the URL
7. Use the code to get your `access_token` (see Step 3)

### Step 3: Set Up `config.json`

Copy the `config.json.example` file and fill in your credentials:

```json
{
  "api": {
    "app_key": "YOUR_APP_KEY",
    "app_secret": "YOUR_APP_SECRET",
    "redirect_uri": "https://yoursite/api/aliexpress-callback",
    "authorization_code": "YOUR_AUTHORIZATION_CODE",
    "access_token": "YOUR_ACCESS_TOKEN",
    "refresh_token": "YOUR_REFRESH_TOKEN"
  },
  "search": {
    "max_price": 79.87,
    "real_products": [
      "1005010044254073",
      "1005007011541705"
    ]
  },
  "locale": {
    "ship_to_country": "US",
    "target_currency": "USD",
    "target_language": "en_US",
    "remove_personal_benefit": "false"
  }
}
```

**Configuration Fields:**

- **app_key**: Your AliExpress application key
- **app_secret**: Your AliExpress application secret
- **redirect_uri**: URL for OAuth callback
- **authorization_code**: Code received from OAuth flow
- **access_token**: Token for API access (get from authorization code)
- **refresh_token**: Token to refresh access token
- **max_price**: Maximum price filter for products
- **real_products**: List of product IDs to search
- **ship_to_country**: Country for shipping
- **target_currency**: Currency for prices
- **target_language**: Language for product data

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually install required packages:

```bash
pip install requests
```

### Step 5: Extract Product IDs from Wholesale Pages

1. Open AliExpress Wholesale page in your browser
2. Open Browser Console (F12)
3. Copy and paste the content of `Extract from Wholesale.js`
4. Run the script
5. You'll get a list of product IDs
6. Add the IDs to `config.json` in the `real_products` array

Example of extracted IDs:
```javascript
// Output in console:
// Product IDs extracted: ["1005010044254073", "1005007011541705", ...]
```

### Step 6: Run the Product Search

```bash
python search_real_products.py
```

The script will:
- Fetch product data from AliExpress API
- Parse product information (title, price, rating, etc.)
- Save results to `search_results.md`

## 📊 Output

Results are saved in `search_results.md` with the following information:
- Product ID
- Product Title
- Price (in target currency)
- Rating
- Sales count
- Image URLs
- Product URL
- ...and more

## 🔧 Advanced Usage

### Refreshing Access Token

If your access token expires, use the refresh token:

```python
import requests

url = "https://api.aliexpress.com/system/oauth2/token"
params = {
    "grant_type": "refresh_token",
    "client_id": "YOUR_APP_KEY",
    "client_secret": "YOUR_APP_SECRET",
    "refresh_token": "YOUR_REFRESH_TOKEN"
}

response = requests.post(url, params=params)
print(response.json())
```

### Customizing Search Filters

Modify the `search` section in `config.json`:

```json
{
  "search": {
    "min_price": 10.00,
    "max_price": 100.00,
    "keywords": "smartphone,android"
  }
}
```

## 📝 License

MIT License - Copyright (c) 2026 Bivex

## 📞 Support

For issues or questions:
- GitHub Issues: https://github.com/bivex/aliexpress-product-search/issues
- Email: support@b-b.top

## ⚠️ Important Notes

- **Rate Limiting**: AliExpress API has rate limits. Don't make too many requests in a short time.
- **API Quota**: Check your API usage in the AliExpress Open Platform console.
- **Authentication**: Keep your `app_secret` and tokens secure. Never commit them to a public repository.
- **Terms of Service**: Make sure your usage complies with AliExpress API terms of service.

## 🛠️ Troubleshooting

### Error: "Invalid app_key or app_secret"
- Check your credentials in `config.json`
- Ensure your application is approved in AliExpress Open Platform

### Error: "Access token expired"
- Use the refresh token to get a new access token
- Or repeat the OAuth authorization flow

### Error: "Rate limit exceeded"
- Wait before making more requests
- Check your API quota in the console

## 📚 Resources

- [AliExpress Open Platform](https://open.aliexpress.com/)
- [AliExpress API Documentation](https://portals.aliexpress.com/help/doc.htm)
- [AliExpress OAuth Guide](https://portals.aliexpress.com/help/doc.htm?docId=107874)
