fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("--version") => println!("{} {}", env!("CARGO_PKG_NAME"), env!("CARGO_PKG_VERSION")),
        name => println!("{}", greeting(name.unwrap_or("world"))),
    }
}

fn greeting(name: &str) -> String {
    format!("Hello, {name}!")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn greets() {
        assert_eq!(greeting("you"), "Hello, you!");
    }
}
