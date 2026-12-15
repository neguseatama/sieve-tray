# A trivial script for the execution policy probe: a plain -File run
# without an -ExecutionPolicy override must reach this line when the
# machine policy allows scripts.
Write-Output 'POLICY-TEST-OK'
