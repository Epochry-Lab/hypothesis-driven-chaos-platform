package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	pb "github.com/GoogleCloudPlatform/microservices-demo/src/checkoutservice/genproto"
)

var integrationHTTPClient = &http.Client{
	Timeout: 5 * time.Second,
}

type reservationRequest struct {
	OrderID   string `json:"order_id"`
	ProductID string `json:"product_id"`
	Quantity  int32  `json:"quantity"`
}

type reservationResponse struct {
	ID int `json:"id"`
}

type fraudRequest struct {
	OrderID             string  `json:"order_id"`
	UserID              string  `json:"user_id"`
	TotalAmount         float64 `json:"total_amount"`
	PaymentMethod       string  `json:"payment_method"`
	BillingCountry      string  `json:"billing_country,omitempty"`
	ShippingCountry     string  `json:"shipping_country,omitempty"`
	AccountAgeDays      *int    `json:"account_age_days,omitempty"`
	PreviousChargebacks *int    `json:"previous_chargebacks,omitempty"`
}

type fraudResponse struct {
	OrderID   string   `json:"order_id"`
	RiskScore float64  `json:"risk_score"`
	Decision  string   `json:"decision"`
	Reasons   []string `json:"reasons"`
}

func serviceURL(envName, defaultURL string) string {
	url := os.Getenv(envName)
	if url == "" {
		url = defaultURL
	}
	return strings.TrimRight(url, "/")
}

func postJSON(ctx context.Context, url string, requestBody interface{}, responseBody interface{}) error {
	data, err := json.Marshal(requestBody)
	if err != nil {
		return err
	}

	req, err := http.NewRequestWithContext(
		ctx,
		http.MethodPost,
		url,
		bytes.NewBuffer(data),
	)
	if err != nil {
		return err
	}

	req.Header.Set("Content-Type", "application/json")

	resp, err := integrationHTTPClient.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return err
	}

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return fmt.Errorf("HTTP %d: %s", resp.StatusCode, string(body))
	}

	if responseBody != nil {
		return json.Unmarshal(body, responseBody)
	}

	return nil
}

func reserveInventory(
	ctx context.Context,
	orderID string,
	items []*pb.CartItem,
) ([]int, error) {
	baseURL := serviceURL(
		"INVENTORY_SERVICE_URL",
		"http://localhost:8000",
	)

	var reservationIDs []int

	for _, item := range items {
		request := reservationRequest{
			OrderID:   orderID,
			ProductID: item.GetProductId(),
			Quantity:  item.GetQuantity(),
		}

		var response reservationResponse

		err := postJSON(
			ctx,
			baseURL+"/reservations",
			request,
			&response,
		)

		if err != nil {
			releaseInventory(ctx, reservationIDs)
			return nil, fmt.Errorf(
				"could not reserve product %s: %w",
				item.GetProductId(),
				err,
			)
		}

		reservationIDs = append(reservationIDs, response.ID)
	}

	return reservationIDs, nil
}

func releaseInventory(ctx context.Context, reservationIDs []int) {
	baseURL := serviceURL(
		"INVENTORY_SERVICE_URL",
		"http://localhost:8000",
	)

	for _, id := range reservationIDs {
		url := fmt.Sprintf(
			"%s/reservations/%d/release",
			baseURL,
			id,
		)

		if err := postJSON(ctx, url, nil, nil); err != nil {
			log.Errorf("failed to release reservation %d: %v", id, err)
		}
	}
}

func confirmInventory(ctx context.Context, reservationIDs []int) error {
	baseURL := serviceURL(
		"INVENTORY_SERVICE_URL",
		"http://localhost:8000",
	)

	for _, id := range reservationIDs {
		url := fmt.Sprintf(
			"%s/reservations/%d/confirm",
			baseURL,
			id,
		)

		if err := postJSON(ctx, url, nil, nil); err != nil {
			return fmt.Errorf(
				"failed to confirm reservation %d: %w",
				id,
				err,
			)
		}
	}

	return nil
}

func checkFraud(
	ctx context.Context,
	orderID string,
	userID string,
	totalAmount float64,
	shippingCountry string,
) (*fraudResponse, error) {

	baseURL := serviceURL(
		"FRAUD_SERVICE_URL",
		"http://localhost:8010",
	)

	var accountAgeDays *int
	var previousChargebacks *int

	if value := os.Getenv("FRAUD_TEST_ACCOUNT_AGE_DAYS"); value != "" {
		age, err := strconv.Atoi(value)
		if err != nil || age < 0 {
			return nil, fmt.Errorf("invalid FRAUD_TEST_ACCOUNT_AGE_DAYS")
		}
		accountAgeDays = &age
	}

	if value := os.Getenv("FRAUD_TEST_PREVIOUS_CHARGEBACKS"); value != "" {
		chargebacks, err := strconv.Atoi(value)
		if err != nil || chargebacks < 0 {
			return nil, fmt.Errorf("invalid FRAUD_TEST_PREVIOUS_CHARGEBACKS")
		}
		previousChargebacks = &chargebacks
	}

	billingCountry := shippingCountry

	if value := os.Getenv("FRAUD_TEST_BILLING_COUNTRY"); value != "" {
	  billingCountry = value
	}

	request := fraudRequest{
		OrderID:             orderID,
		UserID:              userID,
		TotalAmount:         totalAmount,
		PaymentMethod:       "credit_card",
		ShippingCountry:     shippingCountry,
		BillingCountry:      billingCountry,
		AccountAgeDays:      accountAgeDays,
		PreviousChargebacks: previousChargebacks,
	}

	var response fraudResponse

	err := postJSON(
		ctx,
		baseURL+"/fraud/check",
		request,
		&response,
	)

	if err != nil {
		return nil, fmt.Errorf("fraud service request failed: %w", err)
	}

	return &response, nil
}
