import requests
import os
import json
import argparse
from dotenv import load_dotenv
from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware # Keep this for general compatibility, though local nodes usually don't need it

# --- Configuration ---
POI_API_URL = "https://poi.molecule.xyz/api/v1/inventions"

# Note: The PoI API's recipient contract might not be deployed on your local node.
# This script will attempt to send to it. If the contract isn't there, the transaction
# will still be mined (as it's a valid address format) but won't interact with a contract.
# For full local testing of PoI, you'd need to deploy a mock PoI contract or fork a network
# where the real PoI contract exists. This script focuses on the API call and tx submission.

def create_proof_of_invention(api_key, file_paths):
    """Calls the Molecule PoI API."""
    headers = {"Authorization": f"Bearer {api_key}"}
    files_to_upload = []
    for file_path in file_paths:
        if not os.path.exists(file_path):
            print(f"ERROR: File not found at {file_path}")
            return None
        try:
            files_to_upload.append(('files', (os.path.basename(file_path), open(file_path, 'rb'))))
        except Exception as e:
            print(f"ERROR: Error opening file {file_path}: {e}")
            return None

    if not files_to_upload:
        print("ERROR: No valid files provided.")
        return None

    print(f"INFO: Uploading {len(files_to_upload)} file(s) to PoI API ({POI_API_URL})...")
    try:
        response = requests.post(POI_API_URL, headers=headers, files=files_to_upload)
        response.raise_for_status()
        response_data = response.json()
        if response_data.get("success"):
            print("INFO: Proof of Invention data received successfully from API.")
            return response_data
        else:
            print("API ERROR:")
            print(json.dumps(response_data.get("error", response_data), indent=2))
            return None
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred with PoI API: {http_err}")
        try:
            print("API Response (Error):", json.dumps(response.json(), indent=2))
        except: print("API Response (Error, not JSON):", response.text)
    except Exception as e:
        print(f"ERROR: Error during PoI API call: {e}")
    finally:
        for _, file_tuple in files_to_upload:
            if hasattr(file_tuple[1], 'close'): file_tuple[1].close()
    return None

def submit_transaction_to_local_node(rpc_url, private_key, chain_id, transaction_payload, recipient_address):
    """Submits the PoI transaction to the local development node."""
    try:
        w3 = Web3(Web3.HTTPProvider(rpc_url))

        # PoA middleware might not be strictly necessary for Hardhat/Ganache,
        # but doesn't hurt to include if it's available in the web3 version.
        # If it causes an import error for your web3 version, you can comment it out for local dev.
        try:
            w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
        except ImportError:
            print("INFO: ExtraDataToPOAMiddleware not found or needed for this web3 version with local node.")
        except Exception as e:
            print(f"WARNING: Could not inject PoA middleware: {e}")


        if not w3.is_connected():
            print(f"ERROR: Could not connect to local node RPC at {rpc_url}.")
            return None

        account = w3.eth.account.from_key(private_key)
        sender_address = account.address
        print(f"INFO: Using Sender Address (from local node): {sender_address}")

        balance_wei = w3.eth.get_balance(sender_address)
        balance_eth = w3.from_wei(balance_wei, 'ether')
        print(f"INFO: Sender Balance: {balance_eth} Local ETH")

        checksum_recipient = w3.to_checksum_address(recipient_address)
        nonce = w3.eth.get_transaction_count(sender_address)
        
        tx_params = {
            'to': checksum_recipient,
            'value': w3.to_wei(0, 'ether'),
            'gas': 200000, # Default, local nodes are generous
            'gasPrice': w3.eth.gas_price, # Local nodes usually have a fixed or low gas price
            'nonce': nonce,
            'data': transaction_payload,
            'chainId': int(chain_id)
        }

        print("INFO: Estimating gas (local node)...")
        try:
            # Gas estimation might fail if the recipient contract doesn't exist on local node
            estimated_gas = w3.eth.estimate_gas({k: v for k, v in tx_params.items() if k != 'gasPrice'}) # estimate_gas doesn't always like gasPrice
            tx_params['gas'] = int(estimated_gas * 1.2) # Add 20% buffer
            print(f"INFO: Estimated gas: {estimated_gas}, using: {tx_params['gas']}")
        except Exception as e:
            print(f"WARNING: Could not estimate gas on local node (this is common if 'to' contract doesn't exist locally): {e}. Using default gas: {tx_params['gas']}")


        print("INFO: Signing transaction for local node...")
        signed_tx = w3.eth.account.sign_transaction(tx_params, private_key)

        print("INFO: Sending transaction to local node...")
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
        print(f"INFO: Transaction sent to local node! Hash: {tx_hash.hex()}")

        print("INFO: Waiting for transaction receipt from local node...")
        # Local nodes are usually instant, but good practice to wait for receipt
        tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30) 

        if tx_receipt.status == 1:
            print("SUCCESS: Transaction confirmed on local node!")
            print(f"  Block number: {tx_receipt.blockNumber}")
            print(f"  Gas used: {tx_receipt.gasUsed}")
            # For local nodes, there isn't a public explorer link unless you set one up (e.g., with Hardhat UI extensions)
            return tx_hash.hex()
        else:
            print("ERROR: Transaction failed on local node!")
            # Try to decode revert reason if possible (requires Hardhat/Anvil style node usually)
            try:
                error_message = w3.eth.call(tx_params, tx_receipt.blockNumber -1) # May not work on all local nodes
                print(f"  Revert reason (attempt): {error_message.decode()}")
            except:
                pass
            print(json.dumps(tx_receipt, indent=2, default=str))
            return None

    except Exception as e:
        print(f"ERROR: Error during local blockchain transaction: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    load_dotenv() 

    parser = argparse.ArgumentParser(description="Create Molecule PoI and submit to a local EVM node.")
    parser.add_argument("files", nargs='+', help="Path(s) to invention file(s).")
    args = parser.parse_args()

    api_key = os.getenv("MOLECULE_POI_API_KEY")
    local_rpc_url = os.getenv("LOCAL_NODE_RPC_URL")
    local_private_key = os.getenv("LOCAL_DEV_PRIVATE_KEY")
    local_chain_id = os.getenv("LOCAL_CHAIN_ID")

    if not all([api_key, local_rpc_url, local_private_key, local_chain_id]):
        print("ERROR: Missing one or more required environment variables in .env file:")
        print("  MOLECULE_POI_API_KEY, LOCAL_NODE_RPC_URL, LOCAL_DEV_PRIVATE_KEY, LOCAL_CHAIN_ID")
        return

    try:
        local_chain_id = int(local_chain_id)
    except ValueError:
        print(f"ERROR: LOCAL_CHAIN_ID '{local_chain_id}' is not a valid integer.")
        return

    # 1. Create Proof of Invention via API
    poi = create_proof_of_invention(api_key, args.files)
    print(poi)
    poi_result = poi.get('data')
    if not poi_result:
        print("Exiting due to PoI API failure.")
        return

    transaction_details = poi_result.get('transaction', {})
    api_payload = transaction_details.get('data')
    api_recipient = transaction_details.get('to')
    
    if not api_payload or not api_recipient:
        print("ERROR: PoI API response missing transaction payload or recipient.")
        return
        
    print(f"\n--- PoI API Result ---")
    print(f"Transaction Payload (from API): {api_payload}")
    print(f"Transaction Recipient (from API): {api_recipient}")


    # 2. Submit Transaction to Local Node
    print("\n--- Submitting to Local Development Node ---")
    tx_hash_hex = submit_transaction_to_local_node(
        local_rpc_url, 
        local_private_key, 
        local_chain_id, 
        api_payload, 
        api_recipient
    )

    if tx_hash_hex:
        print(f"\n✅ PoI transaction submitted to your local node.")
        print(f"   Transaction Hash: {tx_hash_hex}")
        print(f"   The Merkle Root (your proof's unique ID) is: {api_payload}")
        print("\nINFO: To see this transaction, check the console output of your Hardhat Node or Ganache instance.")
        print("      There isn't a public block explorer for your local node unless you've set one up.")
    else:
        print("\n❌ Failed to submit PoI transaction to your local node.")

if __name__ == "__main__":
    main()