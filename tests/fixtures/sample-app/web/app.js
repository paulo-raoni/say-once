// Lists users from the sample API.
fetch("/users/1").then((r) => r.json()).then((u) => {
  document.getElementById("users").innerHTML = "<li>" + u.name + "</li>";
});
