document
  .getElementById("support-form")
  .addEventListener("submit", async function (event) {
    event.preventDefault();
    const orderid = document.getElementById("order_id").value;
    const question = document.getElementById("question").value;
    const responseElement = document.getElementById("agent-response");

    responseElement.textContent = "Processing your request...";

    console.log({
      order_id: orderid,
      question: question,
    });

    try {
      const response = await fetch("http://127.0.0.1:8000/support", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          order_id: orderid,
          question: question,
        }),
      });
      if (!response.ok) {
        const errorData = await response.json();
        console.log("API validation error:", errorData);
        throw new Error("Server returned an error: " + response.status);
      }

      const data = await response.json();
      responseElement.textContent = data.response;
    } catch (error) {
      console.error("Error:", error);
      responseElement.textContent =
        "Unable to connect to support server. Please try again.";
    }
  });
